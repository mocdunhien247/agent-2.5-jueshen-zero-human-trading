import time
from typing import Any, Callable, Dict, List, Optional, Tuple


class FailoverTTLCache:
    """100% free in-memory TTL cache with sequential multi-source failover."""

    def __init__(self, ttl_seconds: float = 5.0):
        self.ttl_seconds = max(0.5, ttl_seconds)
        self._store: Dict[str, Tuple[float, str, Any]] = {}

    def fetch_with_failover(
        self,
        symbol: str,
        providers: List[Tuple[str, Callable[[str], Any]]],
        now_ts: Optional[float] = None,
    ) -> Tuple[str, Any]:
        now = time.monotonic() if now_ts is None else now_ts
        cached = self._store.get(symbol)
        if cached is not None and (now - cached[0]) < self.ttl_seconds:
            return f"CACHE:{cached[1]}", cached[2]

        last_err: Optional[Exception] = None
        for source_name, fn in providers:
            try:
                value = fn(symbol)
                if value is not None:
                    self._store[symbol] = (now, source_name, value)
                    return source_name, value
            except Exception as exc:
                last_err = exc

        if cached is not None:
            return f"STALE_CACHE:{cached[1]}", cached[2]
        raise RuntimeError(f"ALL_PROVIDERS_FAILED_FOR_{symbol}: {last_err}")
