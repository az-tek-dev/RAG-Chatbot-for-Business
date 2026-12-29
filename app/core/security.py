import hashlib
import hmac
import time
from collections import defaultdict, deque

from fastapi import Header, Request

from app.config import get_settings
from app.core.exceptions import AuthError, RateLimitError


_request_log: dict[str, deque[float]] = defaultdict(deque)


def hash_secret(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def verify_api_key(provided: str | None) -> None:
    settings = get_settings()
    expected = settings.api_key or ""
    if not provided or not expected:
        raise AuthError()
    if not hmac.compare_digest(provided, expected):
        raise AuthError()


def enforce_rate_limit(client_id: str) -> None:
    settings = get_settings()
    now = time.time()
    window = 60.0
    bucket = _request_log[client_id]
    while bucket and now - bucket[0] > window:
        bucket.popleft()
    if len(bucket) >= settings.rate_limit_per_minute:
        raise RateLimitError()
    bucket.append(now)


async def require_api_key(
    request: Request,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> str:
    verify_api_key(x_api_key)
    client_host = request.client.host if request.client else "anonymous"
    client_id = x_api_key or client_host
    enforce_rate_limit(client_id)
    return x_api_key or ""


async def resolve_tenant_id(
    x_tenant_id: str | None = Header(default=None, alias="X-Tenant-Id"),
) -> str:
    settings = get_settings()
    tenant_id = (x_tenant_id or settings.default_tenant_id).strip()
    if not tenant_id:
        tenant_id = settings.default_tenant_id
    if len(tenant_id) > 64 or not all(ch.isalnum() or ch in "-_" for ch in tenant_id):
        raise AuthError("Invalid tenant identifier")
    return tenant_id
