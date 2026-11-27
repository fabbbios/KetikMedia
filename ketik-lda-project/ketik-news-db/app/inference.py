"""Melayani model LDA di dalam aplikasi: teks berita baru -> distribusi topik.

Artefak dibuat oleh pipeline/03_train_lda.py di folder pipeline/models/:
lda_k*.model, dictionary.dict, preprocess.json, stopwords_id.txt.
gensim dan Sastrawi bersifat opsional; tanpa keduanya halaman Prediksi menampilkan petunjuk.
"""
import json
import re
import threading
from functools import lru_cache
from pathlib import Path

_lock = threading.Lock()
_cache = {}


class ModelUnavailable(Exception):
    """Model belum ada / paket belum terpasang. Pesannya aman ditampilkan ke pengguna."""


class Bundle:
    def __init__(self, model, dictionary, stem, min_len, stopwords):
        self.model, self.dictionary, self.min_len, self.stopwords = model, dictionary, min_len, stopwords
        self.num_topics = model.num_topics
        self._stemmer = None
        self._stem_on = stem
        self._stem = lru_cache(maxsize=100_000)(self._stem_word)

    def _stem_word(self, word):
        if self._stemmer is None:
            try:
                from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
            except ImportError as exc:
                raise ModelUnavailable("Paket Sastrawi belum terpasang (pip install Sastrawi).") from exc
            self._stemmer = StemmerFactory().create_stemmer()
        return self._stemmer.stem(word)

    def tokens(self, text):
        text = re.sub(r"https?://\S+|www\.\S+|\S+@\S+", " ", text.lower())
        toks = [t for t in re.findall(r"[a-z]+", text) if len(t) >= self.min_len and t not in self.stopwords]
        if self._stem_on:
            toks = [self._stem(t) for t in toks]
            toks = [t for t in toks if len(t) >= self.min_len and t not in self.stopwords]
        return toks


def load(model_dir):
    """Muat model sekali per proses (di-cache). Melempar ModelUnavailable bila tidak bisa dipakai."""
    key = str(model_dir)
    with _lock:
        if key in _cache:
            return _cache[key]
        folder = Path(model_dir)
        files = sorted(folder.glob("lda_k*.model"), key=lambda p: p.stat().st_mtime) if folder.is_dir() else []
        if not files or not (folder / "dictionary.dict").exists():
            raise ModelUnavailable("Berkas model belum ditemukan. Jalankan pipeline langkah 3 "
                                   "(python pipeline/03_train_lda.py) lalu muat ulang halaman.")
        try:
            from gensim.corpora import Dictionary
            from gensim.models import LdaModel
        except ImportError as exc:
            raise ModelUnavailable("Paket gensim belum terpasang (pip install -r requirements-model.txt).") from exc
        try:
            cfg = json.loads((folder / "preprocess.json").read_text(encoding="utf-8")) \
                if (folder / "preprocess.json").exists() else {}
            sw_file = folder / "stopwords_id.txt"
            stop = {w.strip().lower() for w in sw_file.read_text(encoding="utf-8").splitlines()
                    if w.strip() and not w.startswith("#")} if sw_file.exists() else set()
            bundle = Bundle(LdaModel.load(str(files[-1])), Dictionary.load(str(folder / "dictionary.dict")),
                            bool(cfg.get("stem", True)), int(cfg.get("min_len", 3)), stop)
        except ModelUnavailable:
            raise
        except Exception as exc:
            raise ModelUnavailable("Berkas model ditemukan tetapi tidak dapat dimuat.") from exc
        _cache[key] = bundle
        return bundle


def predict(bundle, text):
    """Kembalikan (daftar (topic_id, probabilitas) terurut turun, jumlah kata dikenal)."""
    bow = bundle.dictionary.doc2bow(bundle.tokens(text))
    known = sum(c for _, c in bow)
    if known < 5:
        raise ValueError("Teks terlalu pendek atau kata-katanya tidak dikenal model (minimal 5 kata dikenal).")
    dist = bundle.model.get_document_topics(bow, minimum_probability=0.0)
    return sorted(((int(t), float(p)) for t, p in dist), key=lambda x: -x[1]), known


def reset_cache():
    with _lock:
        _cache.clear()
