"""Keamanan aplikasi: CSRF, header HTTP, pembatasan login, peran, dan audit."""
import hmac
import secrets
import time
from functools import wraps

from flask import abort, current_app, g, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash  # noqa: F401

from . import db

_attempts = {}  # ip -> daftar waktu gagal login (memori per proses)


def init_app(app):
    @app.before_request
    def _prepare():
        session.setdefault("csrf", secrets.token_hex(16))
        g.user = session.get("user") or {
            "id": None,
            "username": "pengunjung",
            "role": "viewer",
        }
        if request.method == "POST":
            sent = request.form.get("_csrf", "")
            if not hmac.compare_digest(sent, session["csrf"]):
                abort(400)

    @app.after_request
    def _headers(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "same-origin"
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'"
        )
        if current_app.config["COOKIE_SECURE"]:
            resp.headers["Strict-Transport-Security"] = "max-age=31536000"
        return resp

    app.jinja_env.globals["csrf_token"] = lambda: session.get("csrf", "")
    app.jinja_env.filters["rb"] = lambda n: f"{int(n or 0):,}".replace(",", ".")


# --- login ---------------------------------------------------------------
def too_many_attempts(ip, limit=5, window=300):
    now = time.time()
    recent = [t for t in _attempts.get(ip, []) if now - t < window]
    _attempts[ip] = recent
    return len(recent) >= limit


def record_failure(ip):
    _attempts.setdefault(ip, []).append(time.time())


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user"):
            return redirect(url_for("main.login", next=request.full_path))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapped


# --- audit ---------------------------------------------------------------
def audit(action, detail=""):
    user = g.get("user") or {}
    try:
        db.run(
            "INSERT INTO audit_log (user_id, username, action, detail, ip) "
            "VALUES (:uid, :uname, :action, :detail, :ip)",
            uid=user.get("id"),
            uname=user.get("username"),
            action=action,
            detail=(detail or "")[:255],
            ip=request.remote_addr,
        )
    except Exception:  # pencatatan gagal tidak boleh menjatuhkan halaman
        current_app.logger.exception("Gagal menulis audit_log")
