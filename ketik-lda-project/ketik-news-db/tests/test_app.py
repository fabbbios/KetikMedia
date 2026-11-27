import sqlite3

import pytest
from werkzeug.security import generate_password_hash

from app import create_app, security
from tests import seed


@pytest.fixture()
def app(tmp_path):
    security._attempts.clear()  # pembatas login menyimpan state di memori
    path = tmp_path / "test.db"
    conn = sqlite3.connect(path)
    seed.create_schema(conn)
    seed.seed_small(conn)
    seed.create_views(conn)
    conn.executemany(
        "INSERT INTO app_users (username, password_hash, role) VALUES (?,?,?)",
        [("admin", generate_password_hash("rahasia123"), "admin"),
         ("tamu", generate_password_hash("rahasia123"), "viewer")],
    )
    conn.commit()
    conn.close()
    return create_app({"DATABASE_URL": f"sqlite:///{path}", "SECRET_KEY": "uji", "TESTING": True})


def login(client, user="admin", password="rahasia123"):
    client.get("/login")
    with client.session_transaction() as s:
        token = s["csrf"]
    return client.post("/login", data={"username": user, "password": password, "_csrf": token})


def csrf(client):
    with client.session_transaction() as s:
        return s["csrf"]


def test_halaman_butuh_login(app):
    c = app.test_client()
    r = c.get("/dashboard")
    assert r.status_code == 302 and "/login" in r.headers["Location"]
    assert c.get("/").status_code == 302
    login_page = c.get("/login")
    assert login_page.status_code == 200
    assert b'name="username"' in login_page.data and b'name="password"' in login_page.data
    assert b"Dashboard" not in login_page.data
    assert b"Jelajahi analisis" not in login_page.data
    assert b"global-search" not in login_page.data
    assert c.get("/admin/audit").status_code == 302


def test_login_salah_dan_benar(app):
    c = app.test_client()
    assert login(c, password="salah").status_code == 401
    assert login(c).status_code == 302
    dashboard = c.get("/dashboard")
    assert dashboard.status_code == 200
    assert b">6</strong> data tersimpan" in dashboard.data
    assert b">4</strong> berita terbit" in dashboard.data
    assert b"100.0% dari berita terbit" in dashboard.data


def test_post_tanpa_csrf_ditolak(app):
    assert app.test_client().post("/login", data={"username": "admin", "password": "rahasia123"}).status_code == 400


def test_login_dibatasi_setelah_gagal_berulang(app):
    c = app.test_client()
    for _ in range(5):
        login(c, password="salah")
    assert login(c).status_code == 429


def test_api_dasar(app):
    c = app.test_client()
    login(c)
    bulan = c.get("/api/berita-per-bulan").get_json()
    assert bulan["labels"] == ["2024-01", "2024-02", "2024-03"] and sum(bulan["data"]) == 4  # draft tidak dihitung
    kanal = c.get("/api/berita-per-kanal").get_json()
    assert sorted(kanal["labels"]) == ["Nasional", "Olahraga"] and sum(kanal["data"]) == 4


def test_api_topik(app):
    c = app.test_client()
    login(c)
    dist = c.get("/api/topik-distribusi").get_json()
    assert dist["labels"] == ["Politik", "Topik 1"] and dist["data"] == [2, 2]   # label cadangan; run nonaktif diabaikan
    tren = c.get("/api/topik-per-bulan?t=0&t=1&t=99").get_json()               # id tak dikenal dibuang
    assert tren["labels"] == ["2024-01", "2024-02", "2024-03"]
    pol = next(s for s in tren["series"] if s["topic_id"] == 0)["data"]
    assert pol == [100.0, 50.0, 0]                                             # Jan: 1/1, Feb: 1/2, Mar: 0/1
    nas = c.get("/api/topik-per-bulan?t=0&kanal=1").get_json()
    assert nas["series"][0]["data"] == [100.0, 100.0]                          # kanal Nasional hanya topik 0
    assert c.get("/api/evaluasi-k").get_json() == {"labels": ["2", "3", "4"], "data": [0.55, 0.48, 0.41]}


def test_halaman_analisis(app):
    c = app.test_client()
    login(c)
    for url in ("/dashboard", "/topik", "/topik/0", "/analisis/kanal", "/analisis/waktu", "/evaluasi", "/berita"):
        assert c.get(url).status_code == 200, url
    assert c.get("/topik/99").status_code == 404
    kanal = c.get("/analisis/kanal").data
    assert b"Nasional" in kanal and b"Olahraga" in kanal and b"T0" in kanal
    assert b"pemilu" in c.get("/topik").data
    detail = c.get("/topik/0").data
    assert b"Politik" in detail and b"Berita Pemilu 2024" in detail
    assert b"0.5500" in c.get("/evaluasi").data


def test_filter_berita_per_topik(app):
    c = app.test_client()
    login(c)
    assert b"2 berita ditemukan" in c.get("/berita?topik=0").data
    olah = c.get("/berita?topik=1").data
    assert b"Persebaya" in olah and b"Berita Pemilu 2024" not in olah
    assert b"4 berita ditemukan" in c.get("/berita?topik=").data               # kosong = tanpa filter
    assert b"0 berita ditemukan" in c.get("/berita?topik=99").data


def test_tanpa_model_aktif(app, tmp_path):
    import sqlite3
    path = tmp_path / "kosong.db"
    conn = sqlite3.connect(path)
    seed.create_schema(conn)
    seed.create_views(conn)
    conn.execute("INSERT INTO app_users (username, password_hash, role) VALUES ('a', ?, 'admin')",
                 (generate_password_hash("rahasia123"),))
    conn.commit()
    conn.close()
    c = create_app({"DATABASE_URL": f"sqlite:///{path}", "SECRET_KEY": "uji", "TESTING": True}).test_client()
    login(c, "a")
    for url in ("/dashboard", "/topik", "/analisis/kanal", "/analisis/waktu", "/evaluasi", "/berita"):
        assert c.get(url).status_code == 200, url
    assert c.get("/api/topik-per-bulan").get_json() == {"labels": [], "series": []}
    assert c.get("/topik/0").status_code == 404


def test_pencarian_dan_injeksi(app):
    c = app.test_client()
    login(c)
    assert b"Persebaya" in c.get("/berita?q=persebaya").data
    assert b"Draft Belum Terbit" not in c.get("/berita").data
    r = c.get("/berita", query_string={"q": "' OR 1=1 --"})
    assert r.status_code == 200 and b"0 berita ditemukan" in r.data
    # wildcard milik pengguna diperlakukan sebagai teks biasa
    assert b"1 berita ditemukan" in c.get("/berita", query_string={"q": "50%"}).data
    assert b"1 berita ditemukan" in c.get("/berita", query_string={"q": "%"}).data  # hanya judul yang memuat tanda %
    assert b"0 berita ditemukan" in c.get("/berita", query_string={"q": "_"}).data  # bukan wildcard satu karakter
    assert b"4 berita ditemukan" in c.get("/berita?tahun=2024").data
    assert b"0 berita ditemukan" in c.get("/berita?tahun=2025").data


def test_detail_aman_dari_xss_dan_menampilkan_topik(app):
    c = app.test_client()
    login(c)
    html = c.get("/berita/1").data
    assert b"<script>alert(1)</script>" not in html
    assert b"Politik" in html and b"(dominan)" in html and b"80.0%" in html
    assert c.get("/berita/4").status_code == 404  # draft tidak tampil


def test_peran_dan_audit(app):
    admin, tamu = app.test_client(), app.test_client()
    login(admin)
    login(tamu, "tamu")
    assert tamu.get("/admin/audit").status_code == 403
    assert b"login_ok" in admin.get("/admin/audit").data


def test_logout(app):
    c = app.test_client()
    login(c)
    assert c.post("/logout", data={"_csrf": csrf(c)}).status_code == 302
    assert c.get("/dashboard").status_code == 302


def test_header_keamanan(app):
    r = app.test_client().get("/healthz")
    assert r.get_json() == {"status": "ok"}
    assert r.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in r.headers["Content-Security-Policy"]
