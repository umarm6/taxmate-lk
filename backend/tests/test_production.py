"""Production settings and serving the built React app."""
import importlib

import pytest
from fastapi.testclient import TestClient

from app.config import Settings


def test_postgres_urls_get_the_psycopg_driver():
    assert Settings(
        database_url="postgres://u:p@h/db").database_url == "postgresql+psycopg://u:p@h/db"
    assert Settings(
        database_url="postgresql://u:p@h/db?sslmode=require").database_url.startswith("postgresql+psycopg://")
    assert Settings(
        database_url="sqlite:///./x.db").database_url == "sqlite:///./x.db"


def test_production_refuses_the_dev_secret():
    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(environment="production")
    Settings(environment="production", secret_key="x" * 40,
             database_url="postgresql://u:p@host/db")                  # fine


def test_serves_react_app_and_keeps_api_404s(tmp_path, monkeypatch):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<div id=root></div>")
    (tmp_path / "assets" / "app.js").write_text("console.log(1)")
    (tmp_path / "favicon.svg").write_text("<svg/>")
    monkeypatch.setenv("STATIC_DIR", str(tmp_path))

    import app.config
    import app.main
    importlib.reload(app.config)
    main = importlib.reload(app.main)
    try:
        c = TestClient(main.app)
        assert c.get("/").text == "<div id=root></div>"
        # React Router URL
        assert c.get("/invoices").text == "<div id=root></div>"
        assert c.get("/assets/app.js").text == "console.log(1)"
        assert c.get("/favicon.svg").text == "<svg/>"
        # no path escape
        assert c.get("/../../etc/passwd").text == "<div id=root></div>"
        assert c.get("/api/nope").status_code == 404
        assert c.get("/api/health").json()["status"] == "ok"
    finally:
        monkeypatch.delenv("STATIC_DIR")
        importlib.reload(app.config)
        importlib.reload(app.main)


def test_pasted_key_is_cleaned():
    from app.config import Settings
    s = Settings(openrouter_api_key=' "sk-or-abc"\n',
                 openrouter_base_url="https://openrouter.ai/api/v1 ")
    assert s.openrouter_api_key == "sk-or-abc"
    assert s.openrouter_base_url == "https://openrouter.ai/api/v1"


def test_production_refuses_sqlite():
    with pytest.raises(ValueError, match="Postgres"):
        Settings(environment="production", secret_key="x" *
                 40, database_url="sqlite:///./t.db")
