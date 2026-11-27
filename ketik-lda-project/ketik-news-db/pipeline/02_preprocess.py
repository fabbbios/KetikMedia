"""Langkah 2: praproses teks -> token siap LDA.

Tahapan: case folding -> tokenisasi (huruf saja) -> buang token pendek -> buang stopword
-> stemming (Sastrawi, opsional) -> buang stopword lagi -> buang dokumen terlalu pendek.

Contoh:
    python pipeline/02_preprocess.py             # dengan stemming
    python pipeline/02_preprocess.py --no-stem   # tanpa stemming (lebih cepat)

Keluaran: pipeline/data/tokens.jsonl.gz  (satu dokumen per baris: post_id, category_id, published_at, tokens)
"""
import argparse
import gzip
import json
from collections import Counter

import pandas as pd

import config
from common import DATA, load_stopwords, tokenize


def build_stemmer():
    try:
        from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
    except ImportError:
        raise SystemExit("Sastrawi belum terpasang. Jalankan: pip install Sastrawi  (atau pakai --no-stem)")
    return StemmerFactory().create_stemmer()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-stem", action="store_true", help="lewati stemming")
    ap.add_argument("--min-len", type=int, default=config.MIN_TOKEN_LEN)
    ap.add_argument("--min-tokens", type=int, default=config.MIN_DOC_TOKENS)
    ap.add_argument("--min-df-stem", type=int, default=config.MIN_DF_STEM)
    args = ap.parse_args()

    df = pd.read_csv(DATA / "corpus_clean.csv.gz")
    stop = load_stopwords()
    print(f"Korpus: {len(df):,} berita | stopword: {len(stop)} kata")

    # 1) tokenisasi + buang stopword
    docs = [[t for t in tokenize(txt, args.min_len) if t not in stop] for txt in df["text"]]
    df_count = Counter(t for d in docs for t in set(d))
    print(f"Kosakata sebelum stemming: {len(df_count):,} kata unik")

    # 2) stemming dengan cache pada kosakata (jauh lebih cepat daripada men-stem tiap token)
    if not args.no_stem:
        stemmer = build_stemmer()
        vocab = [w for w, c in df_count.items() if c >= args.min_df_stem]
        print(f"Stemming {len(vocab):,} kata (muncul di >= {args.min_df_stem} dokumen) ...")
        cache = {}
        for i, w in enumerate(vocab, 1):
            cache[w] = stemmer.stem(w)
            if i % 5000 == 0:
                print(f"  {i:,}/{len(vocab):,}", end="\r")
        docs = [[cache[t] for t in d if t in cache] for d in docs]   # kata langka dibuang
        docs = [[t for t in d if len(t) >= args.min_len and t not in stop] for d in docs]
        print(f"\nKosakata setelah stemming: {len({t for d in docs for t in d}):,} kata unik")

    # 3) buang dokumen terlalu pendek
    keep = [i for i, d in enumerate(docs) if len(d) >= args.min_tokens]
    print(f"Dokumen dipertahankan: {len(keep):,} dari {len(docs):,} (min. {args.min_tokens} token)")

    (DATA / "preprocess_info.json").write_text(
        json.dumps({"stem": not args.no_stem, "min_len": args.min_len}), encoding="utf-8")
    out = DATA / "tokens.jsonl.gz"
    with gzip.open(out, "wt", encoding="utf-8") as f:
        for i in keep:
            r = df.iloc[i]
            cat = None if pd.isna(r.category_id) else int(r.category_id)
            f.write(json.dumps({"post_id": int(r.post_id), "category_id": cat,
                                "published_at": r.published_at, "tokens": docs[i]}, ensure_ascii=False) + "\n")
    lens = [len(docs[i]) for i in keep]
    if lens:
        print(f"Rata-rata token per dokumen: {sum(lens) / len(lens):.0f} -> {out}")


if __name__ == "__main__":
    main()
