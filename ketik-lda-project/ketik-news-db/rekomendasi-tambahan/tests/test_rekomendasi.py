import importlib.util, os, sqlite3, sys
import numpy as np, pandas as pd, pytest
from sqlalchemy import create_engine, text

P = os.path.join(os.path.dirname(__file__), "..", "pipeline", "05_analisis_publikasi.py")
spec = importlib.util.spec_from_file_location("rek", P)
rek = importlib.util.module_from_spec(spec); spec.loader.exec_module(rek)


def make_db(path, effect=True, n=9000, seed=1):
    rng = np.random.default_rng(seed)
    start = pd.Timestamp("2025-01-01"); end = pd.Timestamp("2026-09-30")
    ts = start + pd.to_timedelta(rng.integers(0, int((end - start).total_seconds()), n), unit="s")
    cat = rng.integers(1, 6, n)
    topic = rng.integers(0, 8, n)
    base = np.array([0, 1.0, 0.5, 1.5, 0.2, 0.8])[cat]
    age = (end - ts).days.to_numpy()
    lv = 4 + base + 0.3 * np.log1p(age) + rng.normal(0, 0.8, n)
    if effect:
        wd = ts.dayofweek.to_numpy() < 5
        lv += np.where(wd & (ts.hour.to_numpy() // 3 == 6), 0.35, 0)   # hari kerja 18-21
        lv += np.where(topic == 3, 0.4, 0)
    views = np.expm1(lv).round().astype(int)
    con = sqlite3.connect(path)
    con.executescript("""
    CREATE TABLE posts(id INTEGER PRIMARY KEY, published_at TEXT, views INT, category_id INT, status TEXT, deleted_at TEXT);
    CREATE TABLE lda_runs(run_id INT, is_active INT);
    CREATE TABLE lda_topics(run_id INT, topic_id INT, label TEXT);
    CREATE TABLE lda_post_topic(run_id INT, post_id INT, topic_id INT, weight REAL, is_dominant INT);
    CREATE TABLE rek_info(run_id INT, dibuat_pada TEXT, n_artikel INT, n_dianalisis INT, min_age_days INT, ref_date TEXT, kw_hari_p REAL, kw_blok_p REAL, kw_topik_p REAL);
    CREATE TABLE rek_slot(run_id INT, hari INT, blok INT, n INT, mean_r REAL, median_r REAL, ci_low REAL, ci_high REAL, selisih_persen REAL, q_value REAL, rekomendasi INT);
    CREATE TABLE rek_topik(run_id INT, topic_id INT, n INT, mean_r REAL, median_r REAL, ci_low REAL, ci_high REAL, selisih_persen REAL, q_value REAL, rekomendasi INT);
    CREATE TABLE rek_topik_waktu(run_id INT, topic_id INT, jenis TEXT, kode INT, n INT, mean_r REAL, median_r REAL, ci_low REAL, ci_high REAL, selisih_persen REAL, q_value REAL, rekomendasi INT);
    """)
    con.execute("INSERT INTO lda_runs VALUES (1,1)")
    con.executemany("INSERT INTO lda_topics VALUES (1,?,?)", [(i, f"Topik {i}") for i in range(8)])
    rows = [(i + 1, str(ts[i]), int(views[i]), int(cat[i]), "PUBLISH", None) for i in range(n)]
    con.executemany("INSERT INTO posts VALUES (?,?,?,?,?,?)", rows)
    con.executemany("INSERT INTO lda_post_topic VALUES (1,?,?,1.0,1)", [(i + 1, int(topic[i])) for i in range(n)])
    con.commit(); con.close()
    return "sqlite:///" + path


def run(url):
    eng = create_engine(url)
    df, n_all, ref = rek.prepare(rek.load(eng))
    return rek.analyse(df, np.random.default_rng(42)), eng, df, n_all, ref


def test_efek_terdeteksi(tmp_path):
    res, *_ = run(make_db(str(tmp_path / "a.db"), effect=True))
    s = res["slot"]
    hit = s[(s.hari < 5) & (s.blok == 6)]
    assert (hit.rekomendasi == 1).sum() >= 3          # sebagian besar hari kerja 18-21 terdeteksi
    assert (s[s.blok != 6].rekomendasi == 1).sum() == 0   # tidak ada slot lain yang salah ditandai naik
    t = res["topik"].set_index("topic_id")
    assert t.loc[3, "rekomendasi"] == 1
    assert res["kw"]["topik"] < 0.001


def test_tanpa_efek_tidak_ada_rekomendasi(tmp_path):
    res, *_ = run(make_db(str(tmp_path / "b.db"), effect=False))
    assert (res["slot"].rekomendasi != 0).sum() == 0
    assert (res["topik"].rekomendasi != 0).sum() == 0


def test_berita_muda_dibuang(tmp_path):
    _, _, df, n_all, ref = run(make_db(str(tmp_path / "c.db")))
    assert len(df) < n_all
    assert ((ref - df.published_at).dt.days >= rek.MIN_AGE_DAYS).all()


def test_bh_monoton():
    q = rek.bh([0.001, 0.04, 0.03, np.nan, 0.5])
    assert np.isnan(q[3]) and q[0] <= q[2] <= q[1] <= q[4] and (q[~np.isnan(q)] <= 1).all()


def test_main_tulis_db(tmp_path, capsys):
    url = make_db(str(tmp_path / "d.db"))
    rek.main(["--url", url, "--out", str(tmp_path / "out")])
    con = sqlite3.connect(str(tmp_path / "d.db"))
    assert con.execute("SELECT COUNT(*) FROM rek_slot").fetchone()[0] == 56
    assert con.execute("SELECT COUNT(*) FROM rek_topik").fetchone()[0] == 8
    assert con.execute("SELECT COUNT(*) FROM rek_info").fetchone()[0] == 1
    rek.main(["--url", url, "--out", str(tmp_path / "out")])      # jalan ulang tidak menggandakan baris
    assert con.execute("SELECT COUNT(*) FROM rek_slot").fetchone()[0] == 56
    assert os.path.exists(tmp_path / "out" / "ringkasan.md")
