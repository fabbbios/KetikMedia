"""Analisis topik dan waktu publikasi terbaik.

Ukuran kinerja berita: views, dinormalkan terhadap median views pada kohort yang sama
(kanal + bulan terbit), sehingga berita lama tidak otomatis "menang" dan kanal besar
tidak otomatis terlihat bagus.   r = ln(1+views) - ln(1+median_kohort)

Cara pakai (dari folder pipeline):
    python 05_analisis_publikasi.py                 # baca DATABASE_URL_ADMIN, tulis ke tabel rek_*
    python 05_analisis_publikasi.py --no-db         # hanya hasilkan CSV di folder out_rekomendasi
"""
import argparse
import os
import warnings
from datetime import datetime

import numpy as np
import pandas as pd
from scipy import stats
from sqlalchemy import create_engine, text

MIN_AGE_DAYS = 30    # berita yang lebih muda dari ini dibuang (views belum matang)
MIN_N = 30           # minimal berita per sel agar diuji
MIN_N_TOPIK_WAKTU = 20
N_BOOT = 2000
SEED = 42
ALPHA = 0.05
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BLOK = [f"{b*3:02d}-{b*3+3:02d}" for b in range(8)]

SQL = """
SELECT p.id AS post_id, p.published_at, p.views, p.category_id,
       d.topic_id, t.label
FROM posts p
JOIN lda_runs r ON r.is_active = 1
JOIN lda_post_topic d ON d.run_id = r.run_id AND d.post_id = p.id AND d.is_dominant = 1
JOIN lda_topics t ON t.run_id = d.run_id AND t.topic_id = d.topic_id
WHERE p.status = 'PUBLISH' AND p.published_at IS NOT NULL AND p.deleted_at IS NULL
"""


def bh(p):
    """Koreksi Benjamini-Hochberg; NaN dibiarkan NaN."""
    p = np.asarray(p, dtype=float)
    q = np.full_like(p, np.nan)
    ok = ~np.isnan(p)
    pv = p[ok]
    if pv.size == 0:
        return q
    order = np.argsort(pv)
    ranked = pv[order] * pv.size / (np.arange(pv.size) + 1)
    ranked = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty_like(pv)
    out[order] = np.minimum(ranked, 1.0)
    q[ok] = out
    return q


def ci_mean(x, rng):
    n = len(x)
    if n > 2000:
        se = x.std(ddof=1) / np.sqrt(n)
        return x.mean() - 1.96 * se, x.mean() + 1.96 * se
    idx = rng.integers(0, n, size=(N_BOOT, n))
    m = x[idx].mean(axis=1)
    return np.percentile(m, 2.5), np.percentile(m, 97.5)


def wilcoxon_p(x):
    x = x[x != 0]
    if len(x) < 10:
        return 1.0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return float(stats.wilcoxon(x).pvalue)


def summarize(df, keys, min_n, rng):
    """Statistik r per kelompok. Kelompok n < min_n hanya dicatat jumlahnya."""
    rows = []
    for k, g in df.groupby(keys):
        k = k if isinstance(k, tuple) else (k,)
        x = g["r"].to_numpy()
        row = dict(zip(keys, k))
        row["n"] = len(x)
        if len(x) >= min_n:
            lo, hi = ci_mean(x, rng)
            row.update(mean_r=x.mean(), median_r=float(np.median(x)), ci_low=lo, ci_high=hi,
                       selisih_persen=(np.exp(x.mean()) - 1) * 100, p=wilcoxon_p(x))
        else:
            row.update(mean_r=np.nan, median_r=np.nan, ci_low=np.nan, ci_high=np.nan,
                       selisih_persen=np.nan, p=np.nan)
        rows.append(row)
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    out["q_value"] = bh(out["p"].to_numpy())
    sig = out["q_value"] < ALPHA
    out["rekomendasi"] = np.where(sig & (out["mean_r"] > 0), 1, np.where(sig & (out["mean_r"] < 0), -1, 0))
    return out.drop(columns="p")


def kruskal(df, keys, min_n):
    groups = [g["r"].to_numpy() for _, g in df.groupby(keys) if len(g) >= min_n]
    if len(groups) < 2:
        return np.nan
    return float(stats.kruskal(*groups).pvalue)


def load(engine):
    with engine.connect() as c:
        df = pd.read_sql(text(SQL), c)
    return df


def prepare(df):
    df = df.copy()
    df["published_at"] = pd.to_datetime(df["published_at"], errors="coerce")
    df["views"] = pd.to_numeric(df["views"], errors="coerce")
    df = df.dropna(subset=["published_at", "views"])
    n_all = len(df)
    ref = df["published_at"].max().normalize()
    df = df[(ref - df["published_at"]).dt.days >= MIN_AGE_DAYS].copy()
    df["bulan"] = df["published_at"].dt.to_period("M").astype(str)
    df["hari"] = df["published_at"].dt.dayofweek
    df["blok"] = df["published_at"].dt.hour // 3
    # median kohort (kanal + bulan); kohort kecil memakai median kanal, lalu median global
    lv = np.log1p(df["views"].clip(lower=0))
    df["lv"] = lv
    coh = df.groupby(["category_id", "bulan"])["lv"].transform("median")
    cnt = df.groupby(["category_id", "bulan"])["lv"].transform("size")
    cat = df.groupby("category_id")["lv"].transform("median")
    base = np.where(cnt >= 10, coh, np.where(df.groupby("category_id")["lv"].transform("size") >= 10, cat, df["lv"].median()))
    df["r"] = df["lv"] - base
    return df, n_all, ref


def analyse(df, rng):
    res = {}
    res["slot"] = summarize(df, ["hari", "blok"], MIN_N, rng)
    res["topik"] = summarize(df, ["topic_id"], MIN_N, rng)
    tw = []
    for jenis in ("hari", "blok"):
        s = summarize(df, ["topic_id", jenis], MIN_N_TOPIK_WAKTU, rng)
        s = s.rename(columns={jenis: "kode"})
        s.insert(1, "jenis", jenis)
        tw.append(s)
    res["topik_waktu"] = pd.concat(tw, ignore_index=True)
    res["kw"] = dict(hari=kruskal(df, ["hari"], MIN_N), blok=kruskal(df, ["blok"], MIN_N),
                     topik=kruskal(df, ["topic_id"], MIN_N))
    return res


def ringkasan(res, labels):
    L = ["# Ringkasan analisis rekomendasi publikasi", ""]
    kw = res["kw"]
    L.append(f"Uji Kruskal-Wallis: hari p={kw['hari']:.4g}, blok jam p={kw['blok']:.4g}, topik p={kw['topik']:.4g}.")
    L.append("p < 0,05 berarti ada perbedaan kinerja antar kelompok. Bila p besar, jangan menyimpulkan 'waktu terbaik'.")
    L.append("")
    s = res["slot"]
    top = s[s["rekomendasi"] == 1].sort_values("mean_r", ascending=False).head(5)
    L.append("## Slot waktu di atas norma kohort (q < 0,05)")
    if top.empty:
        L.append("Tidak ada slot yang bermakna secara statistik.")
    for _, r in top.iterrows():
        L.append(f"- {HARI[int(r.hari)]} {BLOK[int(r.blok)]}: {r.selisih_persen:+.1f}% (n={int(r.n)}, q={r.q_value:.3g})")
    t = res["topik"]
    tt = t[t["rekomendasi"] == 1].sort_values("mean_r", ascending=False).head(5)
    L += ["", "## Topik di atas norma kohort (q < 0,05)"]
    if tt.empty:
        L.append("Tidak ada topik yang bermakna secara statistik.")
    for _, r in tt.iterrows():
        L.append(f"- Topik {int(r.topic_id)} ({labels.get(int(r.topic_id), '-')}): {r.selisih_persen:+.1f}% (n={int(r.n)}, q={r.q_value:.3g})")
    L += ["", "Catatan: ini analisis observasional. Hasilnya menunjukkan keterkaitan, bukan bukti bahwa mengubah jam terbit akan menaikkan views."]
    return "\n".join(L)


def write_db(engine, run_id, res, info):
    with engine.begin() as c:
        for tb in ("rek_slot", "rek_topik", "rek_topik_waktu", "rek_info"):
            c.execute(text(f"DELETE FROM {tb} WHERE run_id=:r"), {"r": run_id})
        c.execute(text("""INSERT INTO rek_info (run_id,dibuat_pada,n_artikel,n_dianalisis,min_age_days,ref_date,kw_hari_p,kw_blok_p,kw_topik_p)
                          VALUES (:run_id,:dibuat,:n_all,:n_used,:age,:ref,:kh,:kb,:kt)"""), info)
    for name, df, cols in (
        ("rek_slot", res["slot"], ["hari", "blok"]),
        ("rek_topik", res["topik"], ["topic_id"]),
        ("rek_topik_waktu", res["topik_waktu"], ["topic_id", "jenis", "kode"]),
    ):
        d = df.copy()
        d.insert(0, "run_id", run_id)
        d = d.astype(object).where(d.notna(), None)
        d.to_sql(name, engine, if_exists="append", index=False)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=os.environ.get("DATABASE_URL_ADMIN"))
    ap.add_argument("--no-db", action="store_true", help="jangan tulis ke tabel rek_*")
    ap.add_argument("--out", default="out_rekomendasi")
    a = ap.parse_args(argv)
    if not a.url:
        raise SystemExit("Isi DATABASE_URL_ADMIN di .env / environment, atau pakai --url.")
    engine = create_engine(a.url)
    raw = load(engine)
    if raw.empty:
        raise SystemExit("Tidak ada data: pastikan ada run LDA aktif dan berita berstatus PUBLISH.")
    df, n_all, ref = prepare(raw)
    if len(df) < 200:
        raise SystemExit(f"Data terlalu sedikit setelah penyaringan ({len(df)} berita).")
    rng = np.random.default_rng(SEED)
    res = analyse(df, rng)
    labels = dict(zip(raw["topic_id"].astype(int), raw["label"]))
    os.makedirs(a.out, exist_ok=True)
    for k in ("slot", "topik", "topik_waktu"):
        res[k].to_csv(os.path.join(a.out, f"rek_{k}.csv"), index=False)
    md = ringkasan(res, labels)
    open(os.path.join(a.out, "ringkasan.md"), "w", encoding="utf-8").write(md)
    print(md)
    if not a.no_db:
        with engine.connect() as c:
            run_id = int(c.execute(text("SELECT run_id FROM lda_runs WHERE is_active=1")).scalar())
        info = dict(run_id=run_id, dibuat=datetime.now(), n_all=n_all, n_used=len(df), age=MIN_AGE_DAYS,
                    ref=ref.date(), kh=res["kw"]["hari"], kb=res["kw"]["blok"], kt=res["kw"]["topik"])
        write_db(engine, run_id, res, info)
        print(f"\nTersimpan ke tabel rek_* untuk run_id={run_id}.")


if __name__ == "__main__":
    main()
