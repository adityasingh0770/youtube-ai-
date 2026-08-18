"""
Basic file-based cache so repeat pipeline runs (or reruns after a crash)
don't re-hit rate-limited APIs (YouTube/NewsAPI) for data fetched recently.

Not a production cache (no locking, no eviction policy) — just enough to
demonstrate caching + keep local dev runs fast and within API quotas.
"""
import hashlib
import json
import os
import time

from . import config


def _cache_path(key: str) -> str:
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return os.path.join(config.CACHE_DIR, f"{digest}.json")


def get(key: str, ttl_seconds: int = None):
    """Returns the cached value for `key`, or None if missing/expired."""
    ttl = ttl_seconds if ttl_seconds is not None else config.CACHE_TTL_SECONDS
    path = _cache_path(key)
    if not os.path.exists(path):
        return None

    with open(path, "r", encoding="utf-8") as f:
        entry = json.load(f)

    age = time.time() - entry["cached_at"]
    if age > ttl:
        return None
    return entry["value"]


def set(key: str, value) -> None:
    path = _cache_path(key)
    entry = {"cached_at": time.time(), "key": key, "value": value}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(entry, f)


def cached_call(key: str, fetch_fn, ttl_seconds: int = None):
    """Return cached value for `key` if fresh, otherwise call fetch_fn(), cache it, and return it."""
    cached = get(key, ttl_seconds)
    if cached is not None:
        return cached, True  # (value, was_cache_hit)

    value = fetch_fn()
    set(key, value)
    return value, False
