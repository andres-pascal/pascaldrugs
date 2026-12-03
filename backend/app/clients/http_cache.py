"""Pooled async HTTP helper with SQLite WAL cache, per-upstream semaphores, singleflight deduplication & 429 backoff."""

import asyncio
from dataclasses import dataclass
import hashlib
import json
import logging
from typing import Any, Literal

import httpx

from app.config import settings
from app.db import async_cache_get, async_cache_set

logger = logging.getLogger("pascal.http")

FetchStatus = Literal["live", "cache", "not_found", "rate_limited", "timeout", "error", "offline"]

_SENSITIVE_PARAM_KEYS = {"api_key", "apikey", "token", "key"}

_shared_client: httpx.AsyncClient | None = None
_semaphores: dict[str, asyncio.Semaphore] = {}
_in_flight: dict[str, asyncio.Future[tuple[Any | None, FetchStatus]]] = {}


@dataclass(frozen=True)
class FetchResult:
    data: Any | None
    status: FetchStatus


def init_http_client(transport: httpx.AsyncBaseTransport | None = None) -> httpx.AsyncClient:
    global _shared_client
    if _shared_client is None or _shared_client.is_closed:
        _shared_client = httpx.AsyncClient(
            timeout=settings.http_timeout_seconds,
            follow_redirects=True,
            limits=httpx.Limits(max_connections=40, max_keepalive_connections=20),
            headers={"User-Agent": f"DrugsConcomitantPascal/{settings.app_version} (non-commercial open research)"},
            transport=transport,
        )
    return _shared_client


async def close_http_client() -> None:
    global _shared_client
    if _shared_client is not None and not _shared_client.is_closed:
        await _shared_client.aclose()
    _shared_client = None
    _semaphores.clear()
    _in_flight.clear()


def _get_semaphore(source: str) -> asyncio.Semaphore:
    bucket = source.split("_")[0]
    if bucket not in _semaphores:
        limit = {
            "openfda": settings.max_concurrent_openfda,
            "cpic": settings.max_concurrent_cpic,
            "rxnorm": settings.max_concurrent_rxnorm,
            "cima": settings.max_concurrent_cima,
        }.get(bucket, 5)
        _semaphores[bucket] = asyncio.Semaphore(limit)
    return _semaphores[bucket]


def make_cache_key(source: str, url: str, params: dict[str, Any] | None = None) -> str:
    """Hash source, URL and non-credential params so rotating API keys never invalidates cache."""
    clean_params = {
        k: v for k, v in (params or {}).items() if k.lower() not in _SENSITIVE_PARAM_KEYS
    }
    raw = json.dumps({"source": source, "url": url, "params": clean_params}, sort_keys=True)
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]
    return f"{source}:{digest}"


async def _execute_live_fetch(
    source: str,
    url: str,
    params: dict[str, Any] | None,
    ttl_seconds: int,
    cache_key: str,
) -> tuple[Any | None, FetchStatus]:
    client = init_http_client()
    sem = _get_semaphore(source)

    async with sem:
        for attempt in range(2):
            try:
                resp = await client.get(url, params=params)
                if resp.status_code == 200:
                    data = resp.json()
                    await async_cache_set(cache_key, source, data, ttl_seconds)
                    return data, "live"
                if resp.status_code == 404:
                    await async_cache_set(cache_key, source, {"_not_found": True}, min(ttl_seconds, 1800))
                    return None, "not_found"
                if resp.status_code in (429, 503):
                    retry_after = resp.headers.get("Retry-After")
                    wait_s = 0.8
                    if retry_after and retry_after.isdigit():
                        wait_s = min(float(retry_after), 2.5)
                    logger.warning(
                        "Upstream %s returned HTTP %s (attempt %d/2)",
                        source,
                        resp.status_code,
                        attempt + 1,
                    )
                    if attempt == 0:
                        await asyncio.sleep(wait_s)
                        continue
                    return None, "rate_limited" if resp.status_code == 429 else "error"
                logger.warning("Upstream %s returned HTTP %s for %s", source, resp.status_code, url)
                return None, "error"
            except httpx.TimeoutException:
                logger.warning("Upstream %s timeout for %s", source, url)
                return None, "timeout"
            except (httpx.HTTPError, ValueError) as exc:
                logger.warning("Upstream %s request error: %s", source, exc)
                return None, "error"
    return None, "error"


async def cached_get_json(
    source: str,
    url: str,
    params: dict[str, Any] | None = None,
    ttl_seconds: int = 86400,
    use_live: bool = True,
) -> tuple[Any | None, FetchStatus]:
    """Return (payload, status) using SQLite cache first, then singleflight pooled live HTTP."""
    key = make_cache_key(source, url, params)
    cached = await async_cache_get(key)
    if cached is not None:
        if isinstance(cached, dict) and cached.get("_not_found"):
            return None, "not_found"
        return cached, "cache"

    if not use_live:
        return None, "offline"

    # Singleflight: coalesce concurrent identical requests
    existing = _in_flight.get(key)
    if existing is not None:
        return await asyncio.shield(existing)

    loop = asyncio.get_running_loop()
    fut: asyncio.Future[tuple[Any | None, FetchStatus]] = loop.create_future()
    _in_flight[key] = fut
    try:
        result = await _execute_live_fetch(source, url, params, ttl_seconds, key)
        if not fut.done():
            fut.set_result(result)
        return result
    except Exception as exc:  # pragma: no cover - defensive guard
        if not fut.done():
            fut.set_result((None, "error"))
        logger.exception("Unexpected error in cached_get_json(%s): %s", source, exc)
        return None, "error"
    finally:
        _in_flight.pop(key, None)
