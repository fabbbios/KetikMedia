"""Buat atau reset akun aplikasi.

Contoh:
    python scripts/create_user.py admin --role admin
    python scripts/create_user.py dosen --role viewer
    python scripts/create_user.py dosen --reset        # ganti password
"""
import argparse
import getpass
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from werkzeug.security import generate_password_hash

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database_config import database_url_from_env, normalize_database_url


def main():
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("username")
    ap.add_argument("--role", choices=["admin", "viewer"], default="viewer")
    ap.add_argument("--reset", action="store_true", help="ganti password akun yang sudah ada")
    args = ap.parse_args()

    password = getpass.getpass("Password (min. 10 karakter): ")
    if len(password) < 10:
        sys.exit("Password terlalu pendek.")
    if password != getpass.getpass("Ulangi password: "):
        sys.exit("Password tidak sama.")

    database_url = os.environ.get("DATABASE_URL", "").strip()
    database_url = normalize_database_url(database_url) if database_url else database_url_from_env()
    if not database_url:
        raise RuntimeError("Atur DATABASE_URL atau variabel koneksi MySQL Railway terlebih dahulu.")

    engine = create_engine(database_url)
    with engine.begin() as conn:
        exists = conn.execute(text("SELECT id FROM app_users WHERE username = :u"), {"u": args.username}).first()
        if exists and not args.reset:
            sys.exit("Username sudah ada. Pakai --reset untuk mengganti password.")
        hashed = generate_password_hash(password)
        if exists:
            conn.execute(text("UPDATE app_users SET password_hash = :h WHERE username = :u"),
                         {"h": hashed, "u": args.username})
        else:
            conn.execute(
                text("INSERT INTO app_users (username, password_hash, role) VALUES (:u, :h, :r)"),
                {"u": args.username, "h": hashed, "r": args.role},
            )
    print("Berhasil:", args.username)


if __name__ == "__main__":
    main()
