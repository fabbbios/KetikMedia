"""Build a SQLAlchemy URL from local or Railway MySQL environment variables."""
import os

from sqlalchemy.engine import URL, make_url


_MYSQL_FIELDS = ("MYSQLHOST", "MYSQLPORT", "MYSQLUSER", "MYSQLPASSWORD", "MYSQLDATABASE")


def normalize_database_url(value):
    """Use PyMySQL when a MySQL URL omits its driver."""
    url = make_url(value)
    if url.drivername == "mysql":
        url = url.set(drivername="mysql+pymysql")
    return url.render_as_string(hide_password=False)


def database_url_from_env(environ=None):
    """Resolve DATABASE_URL, Railway MYSQL_URL, or Railway's individual MySQL fields."""
    env = os.environ if environ is None else environ

    for key in ("DATABASE_URL", "MYSQL_URL"):
        value = env.get(key, "").strip()
        if value:
            return normalize_database_url(value)

    values = {key: env.get(key, "").strip() for key in _MYSQL_FIELDS}
    if not any(values.values()):
        return ""

    missing = [key for key, value in values.items() if not value]
    if missing:
        raise RuntimeError(f"Variabel MySQL belum lengkap: {', '.join(missing)}.")

    try:
        port = int(values["MYSQLPORT"])
    except ValueError as exc:
        raise RuntimeError("MYSQLPORT harus berupa angka.") from exc

    url = URL.create(
        "mysql+pymysql",
        username=values["MYSQLUSER"],
        password=values["MYSQLPASSWORD"],
        host=values["MYSQLHOST"],
        port=port,
        database=values["MYSQLDATABASE"],
        query={"charset": "utf8mb4"},
    )
    return url.render_as_string(hide_password=False)
