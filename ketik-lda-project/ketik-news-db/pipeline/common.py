"""Fungsi bersama pipeline: koneksi database, lokasi folder, dan pembersihan teks."""
import html
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "pipeline" / "data"        # berkas antara (korpus bersih, token)
OUT = ROOT / "pipeline" / "outputs"      # hasil akhir (CSV yang dimuat ke database)
MODELS = ROOT / "pipeline" / "models"    # model LDA tersimpan
STOPWORDS_FILE = ROOT / "pipeline" / "stopwords_id.txt"

for folder in (DATA, OUT, MODELS):
    folder.mkdir(parents=True, exist_ok=True)


def get_engine(write=False):
    """Pembacaan memakai DATABASE_URL_ADMIN bila ada (jika tidak, DATABASE_URL). Penulisan wajib DATABASE_URL_ADMIN."""
    load_dotenv(ROOT / ".env")
    url = os.environ.get("DATABASE_URL_ADMIN")
    if write and not url:
        raise SystemExit("Isi DATABASE_URL_ADMIN di file .env (akun dengan hak tulis, mis. root).")
    url = url or os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL_ADMIN / DATABASE_URL belum diisi di file .env.")
    return create_engine(url, pool_pre_ping=True)


def load_stopwords():
    words = set()
    for line in STOPWORDS_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip().lower()
        if line and not line.startswith("#"):
            words.add(line)
    return words


def html_to_text(raw):
    """Isi berita dari CMS berupa HTML: buang tag, skrip, dan entitas."""
    s = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", raw or "")
    s = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>", " ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s).replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()


def clean_text(s):
    """Buang URL, email, dan spasi berlebih."""
    s = re.sub(r"https?://\S+|www\.\S+", " ", s)
    s = re.sub(r"\S+@\S+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def tokenize(text, min_len):
    """Huruf kecil (case folding), hanya huruf a-z, buang token pendek. Angka dan tanda baca hilang."""
    return [t for t in re.findall(r"[a-z]+", text.lower()) if len(t) >= min_len]
