import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from .database_config import database_url_from_env, normalize_database_url


def create_app(test_config=None):
    load_dotenv()
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", ""),
        DATABASE_URL=os.environ.get("DATABASE_URL", ""),
        COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
        TRUST_PROXY=os.environ.get("TRUST_PROXY", "0") == "1",
        PAGE_SIZE=25,
        MODEL_DIR=os.environ.get("MODEL_DIR") or str(Path(__file__).resolve().parents[1] / "pipeline" / "models"),
    )
    if test_config:
        app.config.update(test_config)

    if app.config["DATABASE_URL"]:
        app.config["DATABASE_URL"] = normalize_database_url(app.config["DATABASE_URL"])
    else:
        app.config["DATABASE_URL"] = database_url_from_env()

    if not app.config["SECRET_KEY"]:
        raise RuntimeError("Variabel SECRET_KEY belum diisi (lihat .env.example).")
    if not app.config["DATABASE_URL"]:
        raise RuntimeError(
            "Koneksi database belum diatur. Isi DATABASE_URL, MYSQL_URL, atau "
            "variabel MySQL Railway (lihat .env.example)."
        )

    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=app.config["COOKIE_SECURE"],
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    )
    if app.config["TRUST_PROXY"]:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

    from . import db, routes, security

    db.init_app(app)
    security.init_app(app)
    app.register_blueprint(routes.bp)
    return app
