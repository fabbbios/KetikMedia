"""Langkah 4: muat hasil LDA (pipeline/outputs/*.csv) ke database dan jadikan run aktif.

Contoh:
    python pipeline/04_load_results.py
    python pipeline/04_load_results.py --purge-old     # hapus run lama setelah run baru aktif

Butuh akun dengan hak tulis (DATABASE_URL_ADMIN di .env). Tabel lda_* dibuat oleh db/06_app_tables.sql.
"""
import argparse
import csv
import json

from sqlalchemy import text

from common import OUT, get_engine

CHUNK = 5000


def read_csv(name):
    with open(OUT / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def insert_chunks(conn, sql, records):
    for i in range(0, len(records), CHUNK):
        conn.execute(text(sql), records[i:i + CHUNK])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--purge-old", action="store_true", help="hapus run lama (nonaktif)")
    args = ap.parse_args()

    info = json.loads((OUT / "run_info.json").read_text(encoding="utf-8"))
    k_eval = [{"k": int(r["k"]), "c": float(r["coherence_cv"])} for r in read_csv("k_eval.csv")]
    saved_labels = {int(r["topic_id"]): (r["label"].strip() or None) for r in read_csv("topic_labels.csv")}
    labels = {topic_id: saved_labels.get(topic_id) for topic_id in range(info["num_topics"])}
    words = [{"t": int(r["topic_id"]), "r": int(r["rank_no"]), "w": r["word"], "p": float(r["weight"])}
             for r in read_csv("topic_words.csv")]
    links = [{"p": int(r["post_id"]), "t": int(r["topic_id"]), "w": float(r["weight"]), "d": int(r["is_dominant"])}
             for r in read_csv("post_topic.csv")]
    topic_ids = list(range(info["num_topics"]))
    if not topic_ids:
        raise SystemExit("topic_labels.csv kosong. Jalankan langkah 3 dulu.")

    engine = get_engine(write=True)
    with engine.begin() as conn:
        res = conn.execute(
            text("INSERT INTO lda_runs (n_docs, n_vocab, num_topics, coherence_cv, params_json, is_active) "
                 "VALUES (:nd, :nv, :k, :c, :pj, 0)"),
            {"nd": info["n_docs"], "nv": info["n_vocab"], "k": info["num_topics"],
             "c": info["coherence_cv"], "pj": json.dumps(info["params"], ensure_ascii=False)},
        )
        run = res.lastrowid
        if k_eval:
            insert_chunks(conn, "INSERT INTO lda_k_eval (run_id, k, coherence_cv) VALUES (:run, :k, :c)",
                          [{"run": run, **r} for r in k_eval])
        insert_chunks(conn, "INSERT INTO lda_topics (run_id, topic_id, label) VALUES (:run, :t, :l)",
                      [{"run": run, "t": t, "l": labels[t]} for t in topic_ids])
        insert_chunks(conn, "INSERT INTO lda_topic_words (run_id, topic_id, rank_no, word, weight) "
                            "VALUES (:run, :t, :r, :w, :p)", [{"run": run, **r} for r in words])
        insert_chunks(conn, "INSERT INTO lda_post_topic (run_id, post_id, topic_id, weight, is_dominant) "
                            "VALUES (:run, :p, :t, :w, :d)", [{"run": run, **r} for r in links])
        conn.execute(text("UPDATE lda_runs SET is_active = CASE WHEN run_id = :run THEN 1 ELSE 0 END"), {"run": run})
        if args.purge_old:
            conn.execute(text("DELETE FROM lda_post_topic WHERE run_id <> :run"), {"run": run})
            conn.execute(text("DELETE FROM lda_topic_words WHERE run_id <> :run"), {"run": run})
            conn.execute(text("DELETE FROM lda_topics WHERE run_id <> :run"), {"run": run})
            conn.execute(text("DELETE FROM lda_k_eval WHERE run_id <> :run"), {"run": run})
            conn.execute(text("DELETE FROM lda_runs WHERE run_id <> :run"), {"run": run})

    print(f"Run #{run} aktif: {info['num_topics']} topik, {info['n_docs']:,} berita, "
          f"{sum(1 for r in links if r['d']):,} penugasan dominan, koherensi c_v {info['coherence_cv']:.4f}.")
    unlabeled = [t for t in topic_ids if labels[t] is None]
    if unlabeled:
        print(f"Catatan: {len(unlabeled)} topik belum berlabel (isi topic_labels.csv, lalu muat ulang).")


if __name__ == "__main__":
    main()
