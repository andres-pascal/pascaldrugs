"""Shared pytest fixtures isolating SQLite cache DB and resetting rate limits & HTTP client."""

import pytest

from app import config
from app.clients.http_cache import close_http_client
from app.db import init_db
from app.main import rate_limiter


@pytest.fixture(autouse=True)
def _isolate_test_state(tmp_path, monkeypatch):
    db_file = tmp_path / "test_pascal.db"
    monkeypatch.setattr(config.settings, "sqlite_path", db_file)
    init_db(db_file)
    rate_limiter.reset()
    yield
    rate_limiter.reset()
