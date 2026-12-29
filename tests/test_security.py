import pytest

from app.core.exceptions import AuthError
from app.core.security import hash_secret, verify_api_key


def test_hash_secret_is_stable():
    assert hash_secret("abc") == hash_secret("abc")
    assert hash_secret("abc") != hash_secret("abcd")


def test_verify_api_key_rejects_missing(monkeypatch):
    monkeypatch.setenv("API_KEY", "test-api-key")
    from app.config import get_settings

    get_settings.cache_clear()
    with pytest.raises(AuthError):
        verify_api_key(None)
    get_settings.cache_clear()
