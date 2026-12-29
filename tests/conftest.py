import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("API_KEY", "test-api-key")
os.environ.setdefault("DEFAULT_TENANT_ID", "demo")
os.environ.setdefault("OPENAI_API_KEY", "")
os.environ.setdefault("SQLITE_PATH", "./data/sqlite/test-rag.db")
os.environ.setdefault("CHROMA_PERSIST_DIR", "./data/chroma-test")
os.environ.setdefault("UPLOAD_DIR", "./data/uploads-test")


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_path = tmp_path / "rag.db"
    monkeypatch.setenv("SQLITE_PATH", str(db_path))
    monkeypatch.setenv("CHROMA_PERSIST_DIR", str(tmp_path / "chroma"))
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setenv("API_KEY", "test-api-key")

    from app.config import get_settings
    from app.db import session as db_session

    get_settings.cache_clear()
    db_session._engine = None
    db_session._session_factory = None

    from app.main import create_app

    app = create_app()
    with TestClient(app) as test_client:
        yield test_client

    get_settings.cache_clear()
    db_session._engine = None
    db_session._session_factory = None


@pytest.fixture()
def auth_headers() -> dict[str, str]:
    return {"X-API-Key": "test-api-key", "X-Tenant-Id": "demo"}
