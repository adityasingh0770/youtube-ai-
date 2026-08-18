"""Retry-safe helper: exponential backoff decorator used around every
outbound API call so transient network errors / rate limits don't crash
the whole daily pipeline run."""
import functools
import time


def retry(max_attempts: int = 3, base_delay: float = 1.0, exceptions=(Exception,)):
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            attempt = 0
            while True:
                attempt += 1
                try:
                    return fn(*args, **kwargs)
                except exceptions as exc:
                    if attempt >= max_attempts:
                        print(f"[retry] {fn.__name__} failed after {attempt} attempts: {exc}")
                        raise
                    delay = base_delay * (2 ** (attempt - 1))
                    print(f"[retry] {fn.__name__} failed (attempt {attempt}/{max_attempts}): {exc} — retrying in {delay:.1f}s")
                    time.sleep(delay)
        return wrapper
    return decorator
