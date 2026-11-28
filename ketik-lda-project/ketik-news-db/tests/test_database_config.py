import pytest
from sqlalchemy.engine import make_url

from app import create_app
from app.database_config import database_url_from_env


def test_railway_mysql_url_uses_pymysql_driver():
    url = database_url_from_env({"MYSQL_URL": "mysql://user:p%40ss@mysql.internal:3306/ketik_media"})
    parsed = make_url(url)

    assert parsed.drivername == "mysql+pymysql"
    assert parsed.username == "user"
    assert parsed.password == "p@ss"
    assert parsed.host == "mysql.internal"
    assert parsed.database == "ketik_media"


def test_railway_mysql_fields_encode_credentials_and_set_charset():
    url = database_url_from_env({
        "MYSQLHOST": "mysql.internal",
        "MYSQLPORT": "3306",
        "MYSQLUSER": "app",
        "MYSQLPASSWORD": "p@ss:/word",
        "MYSQLDATABASE": "ketik_media",
    })
    parsed = make_url(url)

    assert parsed.drivername == "mysql+pymysql"
    assert parsed.password == "p@ss:/word"
    assert parsed.query["charset"] == "utf8mb4"


def test_database_url_takes_precedence_over_railway_url():
    url = database_url_from_env({
        "DATABASE_URL": "sqlite:///local.db",
        "MYSQL_URL": "mysql://user:pass@mysql.internal/db",
    })

    assert url == "sqlite:///local.db"


def test_partial_railway_mysql_configuration_is_explicit():
    with pytest.raises(RuntimeError, match="MYSQLPORT"):
        database_url_from_env({"MYSQLHOST": "mysql.internal"})


def test_flask_app_builds_engine_from_railway_mysql_url(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SECRET_KEY", "test-secret")
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("MYSQL_URL", "mysql://user:pass@mysql.internal:3306/ketik_media")

    app = create_app()

    assert app.extensions["engine"].dialect.driver == "pymysql"
    assert app.config["DATABASE_URL"].startswith("mysql+pymysql://")
    app.extensions["engine"].dispose()
