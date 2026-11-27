"""Langkah 3: pilih jumlah topik (K) lewat koherensi c_v, latih model akhir, hitung topik tiap berita.

Contoh:
    python pipeline/03_train_lda.py                          # sapu K dari config, pilih K terbaik
    python pipeline/03_train_lda.py --k-list 8,10,12,15      # tentukan kandidat K
    python pipeline/03_train_lda.py --k 12                   # lewati sapuan, langsung K = 12

Keluaran di pipeline/outputs/:
    k_eval.csv, run_info.json, topic_words.csv, post_topic.csv,
    topics_preview.csv (bantuan memberi label), topic_labels.csv (isi label manual; tidak ditimpa)
"""
import argparse
import csv
import gzip
import json
import multiprocessing as mp
import random
import shutil

import numpy as np

import config
from common import DATA, MODELS, OUT, STOPWORDS_FILE


def load_tokens():
    ids, cats, texts = [], [], []
    with gzip.open(DATA / "tokens.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            ids.append(r["post_id"])
            texts.append(r["tokens"])
    return ids, texts


def train(corpus, dictionary, k, args, workers):
    from gensim.models import LdaModel, LdaMulticore

    kw = dict(corpus=corpus, id2word=dictionary, num_topics=k, passes=args.passes,
              iterations=args.iterations, chunksize=config.CHUNKSIZE, random_state=args.seed)
    if workers > 1:
        return LdaMulticore(workers=workers, **kw)
    return LdaModel(alpha="symmetric", eta="auto", **kw)


def coherence(model, texts, dictionary):
    from gensim.models import CoherenceModel

    return float(CoherenceModel(model=model, texts=texts, dictionary=dictionary,
                                coherence="c_v", processes=1).get_coherence())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--k", type=int, help="paksa jumlah topik (lewati sapuan K)")
    ap.add_argument("--k-list", default=",".join(map(str, config.K_LIST)))
    ap.add_argument("--passes", type=int, default=config.PASSES)
    ap.add_argument("--iterations", type=int, default=config.ITERATIONS)
    ap.add_argument("--seed", type=int, default=config.SEED)
    ap.add_argument("--no-below", type=int, default=config.NO_BELOW)
    ap.add_argument("--no-above", type=float, default=config.NO_ABOVE)
    ap.add_argument("--sweep-sample", type=int, default=config.SWEEP_SAMPLE)
    ap.add_argument("--coh-sample", type=int, default=config.COH_SAMPLE)
    ap.add_argument("--workers", type=int, default=max(1, (mp.cpu_count() or 2) - 1))
    ap.add_argument("--min-weight", type=float, default=config.MIN_WEIGHT)
    args = ap.parse_args()

    from gensim.corpora import Dictionary

    ids, texts = load_tokens()
    dictionary = Dictionary(texts)
    dictionary.filter_extremes(no_below=args.no_below, no_above=args.no_above, keep_n=config.KEEP_N)
    corpus = [dictionary.doc2bow(t) for t in texts]
    usable = [i for i, b in enumerate(corpus) if b]          # buang dokumen yang kosong setelah penyaringan
    ids, texts, corpus = [ids[i] for i in usable], [texts[i] for i in usable], [corpus[i] for i in usable]
    print(f"Dokumen: {len(ids):,} | kamus: {len(dictionary):,} kata | workers: {args.workers}")

    rng = random.Random(args.seed)

    def sample(n):
        idx = list(range(len(ids))) if not n or n >= len(ids) else rng.sample(range(len(ids)), n)
        return idx

    # --- sapuan K ---------------------------------------------------------------------------
    k_eval = []
    if args.k:
        best_k = args.k
    else:
        sw = sample(args.sweep_sample)
        sw_corpus = [corpus[i] for i in sw]
        coh_idx = sample(args.coh_sample)
        coh_texts = [texts[i] for i in coh_idx]
        for k in [int(x) for x in args.k_list.split(",")]:
            model = train(sw_corpus, dictionary, k, args, args.workers)
            score = coherence(model, coh_texts, dictionary)
            k_eval.append((k, score))
            print(f"  K = {k:>3}  coherence c_v = {score:.4f}")
        best_k = max(k_eval, key=lambda x: (x[1], -x[0]))[0]       # skor tertinggi; seri -> K lebih kecil
        print(f"K terpilih: {best_k}")

    # --- model akhir pada seluruh dokumen ----------------------------------------------------
    print(f"Melatih model akhir (K = {best_k}, {args.passes} passes) pada {len(ids):,} dokumen ...")
    model = train(corpus, dictionary, best_k, args, args.workers)
    final_coh = coherence(model, [texts[i] for i in sample(args.coh_sample)], dictionary)
    print(f"Koherensi c_v model akhir: {final_coh:.4f}")
    model.save(str(MODELS / f"lda_k{best_k}.model"))
    dictionary.save(str(MODELS / "dictionary.dict"))
    # Paket artefak untuk aplikasi (halaman Prediksi): model, kamus, pengaturan praproses, stopword.
    for old in MODELS.glob("lda_k*.model*"):
        if not old.name.startswith(f"lda_k{best_k}.model"):
            old.unlink()
    info_file = DATA / "preprocess_info.json"
    (MODELS / "preprocess.json").write_text(
        info_file.read_text(encoding="utf-8") if info_file.exists() else '{"stem": true, "min_len": 3}', encoding="utf-8")
    shutil.copy(STOPWORDS_FILE, MODELS / "stopwords_id.txt")

    # --- keluaran -----------------------------------------------------------------------------
    with open(OUT / "k_eval.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["k", "coherence_cv"])
        w.writerows(k_eval)

    topic_rows, preview = [], []
    for t in range(best_k):
        words = model.show_topic(t, topn=config.TOPN_WORDS)
        topic_rows += [(t, r, wd, float(p)) for r, (wd, p) in enumerate(words, 1)]
        preview.append((t, ", ".join(wd for wd, _ in words[:8])))
    with open(OUT / "topic_words.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["topic_id", "rank_no", "word", "weight"])
        w.writerows(topic_rows)
    with open(OUT / "topics_preview.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["topic_id", "kata_teratas"])
        w.writerows(preview)
    labels = OUT / "topic_labels.csv"
    if not labels.exists():                                   # jangan menimpa label yang sudah diisi manual
        with open(labels, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["topic_id", "label"])
            w.writerows((t, "") for t in range(best_k))

    n_links = 0
    with open(OUT / "post_topic.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["post_id", "topic_id", "weight", "is_dominant"])
        for pid, bow in zip(ids, corpus):
            dist = model.get_document_topics(bow, minimum_probability=0.0)
            dom = max(dist, key=lambda x: x[1])[0]
            for t, p in dist:
                if t == dom or p >= args.min_weight:
                    w.writerow([pid, t, round(float(p), 6), 1 if t == dom else 0])
                    n_links += 1

    info = {
        "n_docs": len(ids), "n_vocab": len(dictionary), "num_topics": best_k, "coherence_cv": final_coh,
        "params": {"passes": args.passes, "iterations": args.iterations, "seed": args.seed,
                   "no_below": args.no_below, "no_above": args.no_above, "chunksize": config.CHUNKSIZE,
                   "alpha": "symmetric", "min_weight": args.min_weight,
                   "k_list": [k for k, _ in k_eval], "sweep_sample": args.sweep_sample},
    }
    (OUT / "run_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(f"Selesai. {n_links:,} relasi berita-topik ditulis ke {OUT}")
    print("Berikutnya: beri label topik di topic_labels.csv (lihat topics_preview.csv), lalu jalankan langkah 4.")


if __name__ == "__main__":
    np.random.seed(config.SEED)
    main()
