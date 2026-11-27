"""Langkah 1: ambil berita terbit dari database, bersihkan HTML, simpan sebagai korpus bersih.

Contoh:
    python pipeline/01_extract_clean.py
    python pipeline/01_extract_clean.py --since 2024-01-01 --until 2025-12-31
    python pipeline/01_extract_clean.py --limit 2000        # uji coba cepat

Keluaran: pipeline/data/corpus_clean.csv.gz  (post_id, category_id, published_at, text)
"""
import argparse

import pandas as pd
from sqlalchemy import text

import config
from common import DATA, clean_text, get_engine, html_to_text

SQL = (
    "SELECT id, category_id, published_at, title, body FROM posts "
    "WHERE status = 'PUBLISH' AND published_at IS NOT NULL AND deleted_at IS NULL AND body IS NOT NULL"
)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--since", help="tanggal awal terbit, format YYYY-MM-DD")
    ap.add_argument("--until", help="tanggal akhir terbit (inklusif), format YYYY-MM-DD")
    ap.add_argument("--min-chars", type=int, default=config.MIN_CHARS)
    ap.add_argument("--limit", type=int, default=0, help="batasi jumlah berita (0 = semua)")
    ap.add_argument("--no-title", action="store_true", help="jangan gabungkan judul ke teks")
    args = ap.parse_args()

    sql, params = SQL, {}
    if args.since:
        sql += " AND published_at >= :since"
        params["since"] = args.since
    if args.until:
        sql += " AND published_at < :until_excl"
        params["until_excl"] = (pd.Timestamp(args.until) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    sql += " ORDER BY id"
    if args.limit:
        sql += f" LIMIT {int(args.limit)}"

    rows, total, dropped = [], 0, 0
    with get_engine().connect().execution_options(stream_results=True) as conn:
        for chunk in pd.read_sql_query(text(sql), conn, params=params, chunksize=2000):
            for r in chunk.itertuples(index=False):
                total += 1
                body = clean_text(html_to_text(r.body))
                if len(body) < args.min_chars:
                    dropped += 1
                    continue
                full = body if args.no_title or not r.title else f"{r.title}. {body}"
                rows.append((int(r.id), None if pd.isna(r.category_id) else int(r.category_id),
                             str(r.published_at), full))
            print(f"  dibaca {total:,} berita ...", end="\r")

    df = pd.DataFrame(rows, columns=["post_id", "category_id", "published_at", "text"])
    out = DATA / "corpus_clean.csv.gz"
    df.to_csv(out, index=False, compression="gzip")
    print(f"\nBerita dibaca      : {total:,}")
    print(f"Dibuang (< {args.min_chars} huruf): {dropped:,}")
    print(f"Korpus bersih      : {len(df):,} berita -> {out}")
    if len(df):
        print(f"Rentang terbit     : {df.published_at.min()}  s.d.  {df.published_at.max()}")
        print(f"Rata-rata panjang  : {df.text.str.len().mean():.0f} huruf")


if __name__ == "__main__":
    main()
