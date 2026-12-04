"""Connection URLs quote credentials."""

from __future__ import annotations

from pytest import MonkeyPatch

from db.config import get_database_url


def test_constructed_url_quotes_password(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setattr("db.config.load_dotenv", lambda path=None: None)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("POSTGRES_USER", "owner")
    monkeypatch.setenv("POSTGRES_PASSWORD", "p@ss")
    monkeypatch.setenv("POSTGRES_HOST", "localhost")
    monkeypatch.setenv("POSTGRES_PORT", "5432")
    monkeypatch.setenv("POSTGRES_DB", "aquele_trem")

    url = get_database_url()

    assert "p%40ss" in url
    assert "p@ss" not in url.split("@localhost")[0]
