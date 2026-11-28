import json
import re
import secrets
from decimal import Decimal
from html import unescape

from flask import (Blueprint, abort, current_app, g, jsonify, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from . import db, inference
from .security import (admin_required, audit, login_required,
                       record_failure, too_many_attempts)

bp = Blueprint("main", __name__)
_DUMMY_HASH = generate_password_hash("tidak-dipakai")


# --- util ----------------------------------------------------------------
def num(value):
    if value is None:
        return 0
    if isinstance(value, Decimal):
        return float(value)
    return value


def year_of(value):
    return getattr(value, "year", None) or int(str(value)[:4])


def like_pattern(term):
    """Escape wildcard milik pengguna; dipakai bersama ESCAPE '!'."""
    safe = term.replace("!", "!!").replace("%", "!%").replace("_", "!_")
    return f"%{safe}%"


def plain_text(html_text, limit=2500):
    """Isi berita berupa HTML dari CMS. Ditampilkan sebagai teks biasa (aman dari XSS)."""
    t = re.sub(r"(?i)<br\s*/?>|</p>", "\n", html_text or "")
    t = re.sub(r"<[^>]+>", "", t)
    t = unescape(t).replace("\xa0", " ")
    t = re.sub(r"\n\s*\n+", "\n", t).strip()
    return t[:limit] + ("…" if len(t) > limit else "")


# --- autentikasi ---------------------------------------------------------
@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        if session.get("user"):
            return redirect(url_for("main.dashboard"))
        return render_template("login.html", error=None)
    if request.method == "POST":
        ip = request.remote_addr
        if too_many_attempts(ip):
            audit("login_diblokir", ip or "")
            return render_template("login.html", error="Terlalu banyak percobaan. Coba lagi beberapa menit."), 429
        username = request.form.get("username", "").strip()[:50]
        password = request.form.get("password", "")
        user = db.one(
            "SELECT id, username, password_hash, role, is_active FROM app_users WHERE username = :u",
            u=username,
        )
        valid = check_password_hash(user["password_hash"] if user else _DUMMY_HASH, password)
        if user and valid and user["is_active"]:
            session.clear()
            session["csrf"] = secrets.token_hex(16)
            session["user"] = {"id": user["id"], "username": user["username"], "role": user["role"]}
            session.permanent = True
            g.user = session["user"]
            db.run("UPDATE app_users SET last_login_at = CURRENT_TIMESTAMP WHERE id = :id", id=user["id"])
            audit("login_ok")
            nxt = request.args.get("next", "")
            if nxt.startswith("/") and not nxt.startswith("//"):
                return redirect(nxt)
            return redirect(url_for("main.dashboard"))
        record_failure(ip)
        audit("login_gagal", f"user={username}")
        return render_template("login.html", error="Username atau password salah."), 401


@bp.post("/logout")
def logout():
    audit("logout")
    session.clear()
    return redirect(url_for("main.login"))


@bp.get("/healthz")
def healthz():
    db.one("SELECT 1 AS ok")
    db.one("SELECT 1 FROM app_users LIMIT 0")
    db.one("SELECT 1 FROM v_berita LIMIT 0")
    db.one("SELECT 1 FROM v_lda_aktif LIMIT 0")
    return {"status": "ok"}


# --- util LDA ------------------------------------------------------------
def tname(topic_id, label):
    """Nama topik: label manual bila ada, jika tidak 'Topik N'."""
    return label or f"Topik {topic_id}"


def active_run():
    """Model LDA aktif (satu baris) atau None bila belum ada hasil yang dimuat."""
    return db.one("SELECT run_id, created_at, n_docs, n_vocab, num_topics, coherence_cv FROM v_lda_aktif")


def topics_info(run, nwords=6):
    """Daftar topik model aktif: nama, kata kunci teratas, jumlah berita dominan, persentase."""
    if not run:
        return []
    rid = run["run_id"]
    topics = db.rows("SELECT topic_id, label FROM lda_topics WHERE run_id = :r ORDER BY topic_id", r=rid)
    words = {}
    for w in db.rows("SELECT topic_id, word FROM lda_topic_words WHERE run_id = :r AND rank_no <= :n "
                     "ORDER BY topic_id, rank_no", r=rid, n=nwords):
        words.setdefault(w["topic_id"], []).append(w["word"])
    counts = {c["topic_id"]: int(num(c["n"])) for c in
              db.rows("SELECT topic_id, COUNT(*) AS n FROM v_topik_dominan GROUP BY topic_id")}
    total = sum(counts.values()) or 1
    return [{"topic_id": t["topic_id"], "nama": tname(t["topic_id"], t["label"]),
             "kata": ", ".join(words.get(t["topic_id"], [])), "jumlah": counts.get(t["topic_id"], 0),
             "persen": round(100 * counts.get(t["topic_id"], 0) / total, 1)} for t in topics]


# --- halaman -------------------------------------------------------------
@bp.get("/")
@login_required
def index():
    return redirect(url_for("main.dashboard"))


@bp.get("/dashboard")
@login_required
def dashboard():
    berita = db.one("SELECT (SELECT COUNT(*) FROM posts) AS total_data, "
                    "COUNT(*) AS n, COUNT(DISTINCT category_id) AS kanal, "
                    "MIN(published_at) AS awal, MAX(published_at) AS akhir FROM v_berita")
    run = active_run()
    dianalisis = db.one("SELECT COUNT(*) AS n FROM v_topik_dominan")["n"] if run else 0
    cakupan = round(100 * dianalisis / berita["n"], 1) if run and berita["n"] else 0
    return render_template("dashboard.html", berita=berita, run=run, dianalisis=dianalisis, cakupan=cakupan)


def _filters(args):
    where, params = [], {}
    q = args.get("q", "").strip()[:100]
    if q:
        where.append("b.title LIKE :q ESCAPE '!'")
        params["q"] = like_pattern(q)
    kanal = args.get("kanal", type=int)
    if kanal:
        where.append("b.category_id = :kanal")
        params["kanal"] = kanal
    tahun = args.get("tahun", type=int)
    if tahun and 2000 <= tahun <= 2100:
        where.append("b.published_at >= :t0 AND b.published_at < :t1")
        params["t0"], params["t1"] = f"{tahun}-01-01", f"{tahun + 1}-01-01"
    topik = args.get("topik", type=int)
    if topik is not None:
        where.append("b.id IN (SELECT post_id FROM v_topik_dominan WHERE topic_id = :topik)")
        params["topik"] = topik
    clause = (" WHERE " + " AND ".join(where)) if where else ""
    return clause, params, q, kanal, tahun, topik


@bp.get("/berita")
@login_required
def berita_list():
    clause, params, q, kanal, tahun, topik = _filters(request.args)
    size = current_app.config["PAGE_SIZE"]
    page = min(max(request.args.get("page", 1, type=int), 1), 100000)
    total = db.one("SELECT COUNT(*) AS n FROM v_berita b" + clause, **params)["n"]
    items = db.rows(
        "SELECT b.id, b.title, b.kanal, b.views, b.published_at, d.topic_id, t.label "
        "FROM v_berita b "
        "LEFT JOIN v_topik_dominan d ON d.post_id = b.id "
        "LEFT JOIN lda_topics t ON t.run_id = d.run_id AND t.topic_id = d.topic_id" + clause
        + " ORDER BY b.published_at DESC, b.id DESC LIMIT :lim OFFSET :off",
        lim=size, off=(page - 1) * size, **params,
    )
    for it in items:
        it["topik_nama"] = tname(it["topic_id"], it["label"]) if it["topic_id"] is not None else None
    kanal_opsi = db.rows("SELECT DISTINCT category_id AS id, kanal AS nama FROM v_berita ORDER BY kanal")
    rentang = db.one("SELECT MIN(published_at) AS a, MAX(published_at) AS b FROM v_berita")
    tahun_opsi = []
    if rentang and rentang["a"]:
        tahun_opsi = list(range(year_of(rentang["b"]), year_of(rentang["a"]) - 1, -1))
    return render_template(
        "berita.html", items=items, total=total, page=page, pages=max(1, -(-total // size)),
        q=q, kanal=kanal, tahun=tahun, topik=topik, kanal_opsi=kanal_opsi, tahun_opsi=tahun_opsi,
        topik_opsi=topics_info(active_run(), nwords=0),
    )


@bp.get("/berita/<int:pid>")
@login_required
def berita_detail(pid):
    post = db.one(
        "SELECT p.id, p.title, p.caption, p.body, p.views, p.published_at, v.kanal "
        "FROM posts p JOIN v_berita v ON v.id = p.id WHERE p.id = :id",
        id=pid,
    )
    if not post:
        abort(404)
    tags = db.rows(
        "SELECT pt.tag_id, t.name FROM post_tag pt LEFT JOIN tags t ON t.id = pt.tag_id "
        "WHERE pt.post_id = :id ORDER BY pt.tag_id", id=pid)
    fotos = db.rows("SELECT filename, caption FROM image_posts WHERE post_id = :id ORDER BY id LIMIT 12", id=pid)
    terkait = db.rows(
        "SELECT v.id, v.title FROM post_relations r JOIN v_berita v ON v.id = r.post_relation "
        "WHERE r.post_id = :id ORDER BY v.published_at DESC LIMIT 10", id=pid)
    topik = [
        {"topic_id": r["topic_id"], "nama": tname(r["topic_id"], r["label"]),
         "persen": round(100 * float(num(r["weight"])), 1), "dominan": bool(r["is_dominant"])}
        for r in db.rows(
            "SELECT pt.topic_id, pt.weight, pt.is_dominant, t.label FROM lda_post_topic pt "
            "JOIN v_lda_aktif a ON a.run_id = pt.run_id "
            "LEFT JOIN lda_topics t ON t.run_id = pt.run_id AND t.topic_id = pt.topic_id "
            "WHERE pt.post_id = :id ORDER BY pt.weight DESC", id=pid)
    ]
    return render_template(
        "berita_detail.html", post=post, teks=plain_text(post["body"]),
        tags=[t["name"] or f"Tag #{t['tag_id']}" for t in tags],
        fotos=fotos, terkait=terkait, topik=topik,
    )


@bp.get("/topik")
@login_required
def topik():
    run = active_run()
    return render_template("topik.html", run=run, topics=topics_info(run))


@bp.get("/topik/<int:tid>")
@login_required
def topik_detail(tid):
    run = active_run()
    t = db.one("SELECT t.topic_id, t.label FROM lda_topics t JOIN v_lda_aktif a ON a.run_id = t.run_id "
               "WHERE t.topic_id = :t", t=tid) if run else None
    if not t:
        abort(404)
    kata = db.rows("SELECT w.rank_no, w.word, w.weight FROM lda_topic_words w JOIN v_lda_aktif a ON a.run_id = w.run_id "
                   "WHERE w.topic_id = :t ORDER BY w.rank_no", t=tid)
    top_w = max([float(num(k["weight"])) for k in kata] or [1.0]) or 1.0
    for k in kata:
        k["lebar"] = max(1, round(100 * float(num(k["weight"])) / top_w / 5) * 5)   # 5..100, kelipatan 5 (kelas CSS w5..w100)
    per_kanal = db.rows(
        "SELECT d.category_id, d.kanal, COUNT(*) AS n FROM v_topik_dominan d WHERE d.topic_id = :t "
        "GROUP BY d.category_id, d.kanal ORDER BY COUNT(*) DESC LIMIT 15", t=tid)
    total_t = sum(int(num(k["n"])) for k in per_kanal) or 1
    for k in per_kanal:
        k["persen"] = round(100 * int(num(k["n"])) / total_t, 1)
    wakil = db.rows(
        "SELECT b.id, b.title, b.kanal, b.published_at, d.weight FROM v_topik_dominan d "
        "JOIN v_berita b ON b.id = d.post_id WHERE d.topic_id = :t ORDER BY d.weight DESC, b.id LIMIT 10", t=tid)
    return render_template("topik_detail.html", tid=tid, nama=tname(tid, t["label"]), kata=kata,
                           per_kanal=per_kanal, wakil=wakil)


@bp.get("/analisis/kanal")
@login_required
def analisis_kanal():
    run = active_run()
    topics = topics_info(run)
    matrix, kanal_rows = {}, []
    if run:
        for r in db.rows("SELECT category_id, kanal, topic_id, COUNT(*) AS n FROM v_topik_dominan "
                         "GROUP BY category_id, kanal, topic_id"):
            matrix.setdefault((r["category_id"], r["kanal"]), {})[r["topic_id"]] = int(num(r["n"]))
        ranked = sorted(matrix.items(), key=lambda kv: -sum(kv[1].values()))[:25]
        for (cid, nama), cells in ranked:
            total = sum(cells.values())
            dom = max(cells, key=cells.get)
            kanal_rows.append({
                "kanal": nama, "total": total, "dominan": dom,
                "cells": [{"persen": round(100 * cells.get(t["topic_id"], 0) / total, 1),
                           "bin": min(int(100 * cells.get(t["topic_id"], 0) / total // 10), 9),
                           "dom": t["topic_id"] == dom} for t in topics],
            })
    return render_template("analisis_kanal.html", run=run, topics=topics, kanal_rows=kanal_rows)


@bp.get("/analisis/waktu")
@login_required
def analisis_waktu():
    run = active_run()
    topics = topics_info(run)
    dipilih = [t for t in request.args.getlist("t", type=int) if t in {x["topic_id"] for x in topics}][:8]
    if not dipilih:
        dipilih = [t["topic_id"] for t in sorted(topics, key=lambda x: -x["jumlah"])[:4]]
    kanal = request.args.get("kanal", type=int)
    kanal_opsi = db.rows("SELECT DISTINCT category_id AS id, kanal AS nama FROM v_topik_dominan ORDER BY kanal") if run else []
    return render_template("analisis_waktu.html", run=run, topics=topics, dipilih=dipilih,
                           kanal=kanal, kanal_opsi=kanal_opsi)


@bp.get("/evaluasi")
@login_required
def evaluasi():
    runs = db.rows("SELECT run_id, created_at, n_docs, n_vocab, num_topics, coherence_cv, params_json, is_active "
                   "FROM lda_runs ORDER BY run_id DESC")
    aktif = next((r for r in runs if r["is_active"]), None)
    params = {}
    if aktif and aktif["params_json"]:
        try:
            params = json.loads(aktif["params_json"])
        except ValueError:
            params = {}
    k_eval = db.rows("SELECT k, coherence_cv FROM lda_k_eval WHERE run_id = :r ORDER BY k",
                     r=aktif["run_id"]) if aktif else []
    return render_template("evaluasi.html", runs=runs, aktif=aktif, params=params, k_eval=k_eval)


MAX_PREDIKSI_CHARS = 20000


@bp.route("/prediksi", methods=["GET", "POST"])
@login_required
def prediksi():
    """Model LDA dilayani langsung: tempel teks berita -> distribusi topik. Teks tidak disimpan."""
    run = active_run()
    teks, hasil, galat, known = "", [], None, 0
    if request.method == "POST":
        teks = request.form.get("teks", "").strip()[:MAX_PREDIKSI_CHARS]
        try:
            bundle = inference.load(current_app.config["MODEL_DIR"])
            if run and bundle.num_topics != run["num_topics"]:
                raise inference.ModelUnavailable(
                    f"Model di folder models ({bundle.num_topics} topik) tidak sama dengan model aktif di database "
                    f"({run['num_topics']} topik). Jalankan ulang pipeline langkah 3 dan 4.")
            ranked, known = inference.predict(bundle, teks)
            names = {t["topic_id"]: t["nama"] for t in topics_info(run, nwords=0)}
            hasil = [{"topic_id": t, "nama": names.get(t, f"Topik {t}"), "persen": round(100 * p, 1),
                      "lebar": min(100, max(5, round(100 * p / 5) * 5))} for t, p in ranked[:5]]
            audit("prediksi_topik", f"{len(teks)} karakter")
        except (inference.ModelUnavailable, ValueError) as exc:
            galat = str(exc)
    return render_template("prediksi.html", run=run, teks=teks, hasil=hasil, galat=galat, known=known,
                           maks=MAX_PREDIKSI_CHARS)


@bp.get("/admin/audit")
@admin_required
def audit_view():
    logs = db.rows("SELECT created_at, username, action, detail, ip FROM audit_log ORDER BY id DESC LIMIT 200")
    return render_template("audit.html", logs=logs)


# --- API untuk grafik ----------------------------------------------------
@bp.get("/api/berita-per-bulan")
@login_required
def api_berita_per_bulan():
    r = db.rows("SELECT bulan, SUM(jumlah) AS jumlah FROM v_berita_per_bulan GROUP BY bulan ORDER BY bulan")
    return jsonify(labels=[x["bulan"] for x in r], data=[int(num(x["jumlah"])) for x in r])


@bp.get("/api/berita-per-kanal")
@login_required
def api_berita_per_kanal():
    r = db.rows("SELECT kanal, SUM(jumlah) AS jumlah FROM v_berita_per_bulan "
                "GROUP BY kanal ORDER BY SUM(jumlah) DESC LIMIT 10")
    return jsonify(labels=[x["kanal"] for x in r], data=[int(num(x["jumlah"])) for x in r])


@bp.get("/api/topik-distribusi")
@login_required
def api_topik_distribusi():
    t = topics_info(active_run(), nwords=0)
    return jsonify(labels=[x["nama"] for x in t], data=[x["jumlah"] for x in t])


@bp.get("/api/topik-per-bulan")
@login_required
def api_topik_per_bulan():
    """Porsi (%) tiap topik terhadap seluruh berita bulan itu. Parameter: t=<id> (maks. 8), kanal=<id>."""
    run = active_run()
    if not run:
        return jsonify(labels=[], series=[])
    names = {t["topic_id"]: t["nama"] for t in topics_info(run, nwords=0)}
    pilih = [t for t in request.args.getlist("t", type=int) if t in names][:8]
    kanal = request.args.get("kanal", type=int)
    sql = "SELECT bulan, topic_id, COUNT(*) AS n FROM v_topik_dominan"
    params = {}
    if kanal:
        sql += " WHERE category_id = :kanal"
        params["kanal"] = kanal
    rows_ = db.rows(sql + " GROUP BY bulan, topic_id ORDER BY bulan", **params)
    months = sorted({r["bulan"] for r in rows_})
    total = {m: 0 for m in months}
    cell = {}
    for r in rows_:
        n = int(num(r["n"]))
        total[r["bulan"]] += n
        cell[(r["bulan"], r["topic_id"])] = n
    series = [{"topic_id": t, "nama": names[t],
               "data": [round(100 * cell.get((m, t), 0) / total[m], 2) if total[m] else 0 for m in months]}
              for t in pilih]
    return jsonify(labels=months, series=series)


@bp.get("/api/evaluasi-k")
@login_required
def api_evaluasi_k():
    run = active_run()
    r = db.rows("SELECT k, coherence_cv FROM lda_k_eval WHERE run_id = :r ORDER BY k", r=run["run_id"]) if run else []
    return jsonify(labels=[str(x["k"]) for x in r], data=[round(float(num(x["coherence_cv"])), 4) for x in r])
