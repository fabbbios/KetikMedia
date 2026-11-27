"""Bantuan pengujian: membuat database SQLite berisi struktur mini + view dari db/05_views.sql.

Pengujian memakai SQLite (tanpa server MySQL). View ditulis dalam dialek MySQL, lalu
diterjemahkan otomatis dengan sqlglot, sehingga file SQL yang sama ikut teruji.
"""
import sqlite3
from pathlib import Path

import sqlglot

ROOT = Path(__file__).resolve().parents[1]

TABLES = """
CREATE TABLE posts (id INTEGER PRIMARY KEY, title TEXT, slug TEXT, caption TEXT, body TEXT,
                    views INTEGER, status TEXT, category_id INTEGER, published_at TEXT, deleted_at TEXT);
CREATE TABLE categories (id INTEGER PRIMARY KEY, name TEXT, slug TEXT);
CREATE TABLE tags (id INTEGER PRIMARY KEY, name TEXT, slug TEXT);
CREATE TABLE post_tag (id INTEGER PRIMARY KEY, post_id INTEGER, tag_id INTEGER);
CREATE TABLE image_posts (id INTEGER PRIMARY KEY, title TEXT, filename TEXT, caption TEXT,
                          post_id INTEGER, created_at TEXT);
CREATE TABLE post_relations (id INTEGER PRIMARY KEY, post_id INTEGER, post_relation INTEGER);
CREATE TABLE app_users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password_hash TEXT,
                        role TEXT, is_active INTEGER DEFAULT 1, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        last_login_at TEXT);
CREATE TABLE audit_log (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, username TEXT, action TEXT,
                        detail TEXT, ip TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE lda_runs (run_id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                       n_docs INTEGER NOT NULL, n_vocab INTEGER NOT NULL, num_topics INTEGER NOT NULL,
                       coherence_cv REAL, params_json TEXT, is_active INTEGER NOT NULL DEFAULT 0);
CREATE TABLE lda_k_eval (run_id INTEGER, k INTEGER, coherence_cv REAL NOT NULL, PRIMARY KEY (run_id, k));
CREATE TABLE lda_topics (run_id INTEGER, topic_id INTEGER, label TEXT, PRIMARY KEY (run_id, topic_id));
CREATE TABLE lda_topic_words (run_id INTEGER, topic_id INTEGER, rank_no INTEGER, word TEXT, weight REAL,
                              PRIMARY KEY (run_id, topic_id, rank_no));
CREATE TABLE lda_post_topic (run_id INTEGER, post_id INTEGER, topic_id INTEGER, weight REAL,
                             is_dominant INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (run_id, post_id, topic_id));
"""


def create_schema(conn: sqlite3.Connection):
    conn.executescript(TABLES)


def create_views(conn: sqlite3.Connection):
    """Terjemahkan view MySQL di db/05_views.sql ke SQLite dan buat di koneksi ini."""
    sql = (ROOT / "db" / "05_views.sql").read_text(encoding="utf-8")
    sql = "\n".join(line for line in sql.splitlines() if not line.strip().startswith("--"))
    for stmt in filter(str.strip, sql.split(";")):
        tree = sqlglot.parse_one(stmt, read="mysql")
        name = tree.this.name
        select = tree.expression.sql(dialect="sqlite")
        conn.execute(f"DROP VIEW IF EXISTS {name}")
        conn.execute(f"CREATE VIEW {name} AS {select}")


def seed_small(conn: sqlite3.Connection):
    """Data mini: 2 kanal, 3 bulan, 2 topik yang dikenal sehingga hasil tes bisa dihitung manual."""
    conn.executemany("INSERT INTO categories VALUES (?,?,?)", [(1, "Nasional", "nasional"), (2, "Olahraga", "olahraga")])
    conn.executemany("INSERT INTO tags VALUES (?,?,?)", [(10, "pemilu", "pemilu"), (11, "sepak-bola", "sepak-bola")])
    posts = [
        (1, "Berita Pemilu 2024", "pemilu-2024", "Foto TPS",
         "<p>Isi <b>berita</b> &quot;pemilu&quot;<br />baris dua</p><script>alert(1)</script>",
         120, "PUBLISH", 1, "2024-01-10 08:00:00"),
        (2, "Persebaya Menang 3-0", "persebaya", None, "<p>Pertandingan seru.</p>", 300, "PUBLISH", 2, "2024-02-11 09:00:00"),
        (3, "Diskon 50% Akhir Tahun", "diskon", None, "<p>Promo.</p>", 5, "PUBLISH", 1, "2024-02-20 10:00:00"),
        (4, "Draft Belum Terbit", "draft", None, "<p>x</p>", 0, "DRAFT", 1, None),
        (5, "Arema Imbang", "arema", None, "<p>Bola.</p>", 50, "PUBLISH", 2, "2024-03-05 10:00:00"),
    ]
    conn.executemany("INSERT INTO posts (id,title,slug,caption,body,views,status,category_id,published_at) VALUES (?,?,?,?,?,?,?,?,?)", posts)
    conn.execute("INSERT INTO posts VALUES (6,'Sudah Dihapus','dihapus',NULL,'<p>x</p>',1,'PUBLISH',1,'2024-03-06 10:00:00','2024-04-01 00:00:00')")
    conn.executemany("INSERT INTO post_tag (post_id, tag_id) VALUES (?,?)", [(1, 10), (2, 11), (3, 99)])
    conn.execute("INSERT INTO image_posts (title, filename, caption, post_id, created_at) "
                 "VALUES ('a','a.webp','cap',1,'2024-01-10 08:00:00')")
    conn.execute("INSERT INTO post_relations (post_id, post_relation) VALUES (1, 2)")

    # Model LDA aktif (run 1) dan model lama (run 2, nonaktif) untuk menguji pemilihan run aktif.
    conn.execute("INSERT INTO lda_runs (run_id, n_docs, n_vocab, num_topics, coherence_cv, params_json, is_active) "
                 "VALUES (1, 4, 100, 2, 0.55, '{\"passes\": 10}', 1)")
    conn.execute("INSERT INTO lda_runs (run_id, n_docs, n_vocab, num_topics, coherence_cv, is_active) "
                 "VALUES (2, 4, 90, 2, 0.30, 0)")
    conn.executemany("INSERT INTO lda_k_eval VALUES (?,?,?)", [(1, 2, 0.55), (1, 3, 0.48), (1, 4, 0.41)])
    conn.executemany("INSERT INTO lda_topics VALUES (?,?,?)", [(1, 0, "Politik"), (1, 1, None), (2, 0, "Lama")])
    conn.executemany(
        "INSERT INTO lda_topic_words VALUES (?,?,?,?,?)",
        [(1, 0, 1, "pemilu", 0.05), (1, 0, 2, "calon", 0.03), (1, 1, 1, "bola", 0.06), (1, 1, 2, "liga", 0.04)],
    )
    # berita 1,3 -> topik 0 ; berita 2,5 -> topik 1 (dominan), plus bobot kecil topik lain
    conn.executemany(
        "INSERT INTO lda_post_topic VALUES (1,?,?,?,?)",
        [(1, 0, 0.8, 1), (1, 1, 0.2, 0), (2, 1, 0.9, 1), (3, 0, 0.6, 1), (3, 1, 0.4, 0), (5, 1, 0.7, 1)],
    )
    conn.execute("INSERT INTO lda_post_topic VALUES (2, 2, 0, 0.99, 1)")  # run nonaktif: harus diabaikan
