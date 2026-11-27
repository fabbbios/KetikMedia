"""Akses database. Semua query memakai parameter bernama (anti SQL injection)."""
from flask import current_app
from sqlalchemy import create_engine, text


def init_app(app):
    app.extensions["engine"] = create_engine(
        app.config["DATABASE_URL"], pool_pre_ping=True, pool_recycle=1800
    )


def _engine():
    return current_app.extensions["engine"]


def rows(sql, **params):
    with _engine().connect() as conn:
        return [dict(r) for r in conn.execute(text(sql), params).mappings()]


def one(sql, **params):
    result = rows(sql, **params)
    return result[0] if result else None


def run(sql, **params):
    with _engine().begin() as conn:
        conn.execute(text(sql), params)
