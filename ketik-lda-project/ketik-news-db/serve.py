"""Menjalankan aplikasi dengan server produksi (waitress). Berjalan di Windows, macOS, dan Linux.

    python serve.py                      # http://127.0.0.1:8000  (hanya laptop ini)
    HOST=0.0.0.0 python serve.py         # bisa diakses perangkat lain di jaringan / server
Variabel HOST dan PORT bisa diisi di file .env.
"""
import os

from dotenv import load_dotenv
from waitress import serve

from app import create_app

if __name__ == "__main__":
    load_dotenv()
    host, port = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8000"))
    print(f"Aplikasi berjalan di http://{host}:{port}  (tekan Ctrl+C untuk berhenti)")
    serve(create_app(), host=host, port=port, threads=8)
