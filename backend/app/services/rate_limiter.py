"""In-memory sliding-window rate limiter for brute-force prevention."""

import asyncio
import time
from collections import defaultdict

from fastapi import HTTPException, Request

from app.core.config import settings


class InMemoryRateLimiter:
    """Tracks request timestamps per client IP within sliding time windows."""

    def __init__(self) -> None:
        self._requests: dict[str, list[float]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def check_rate_limit(
        self,
        key: str,
        max_requests: int,
        window_seconds: int = 60,
    ) -> None:
        """Enforces rate limit or raises HTTP 429 Too Many Requests."""
        now = time.time()
        window_start = now - window_seconds

        async with self._lock:
            timestamps = self._requests[key]
            # Prune timestamps outside current sliding window
            self._requests[key] = [t for t in timestamps if t > window_start]

            if len(self._requests[key]) >= max_requests:
                earliest = self._requests[key][0]
                retry_after = max(1, int(earliest + window_seconds - now))
                raise HTTPException(
                    status_code=429,
                    detail="Too many authentication attempts. Please try again later.",
                    headers={"Retry-After": str(retry_after)},
                )

            self._requests[key].append(now)

    def reset_for_key(self, key: str) -> None:
        """Clears recorded requests for a specific key upon successful action."""
        if key in self._requests:
            del self._requests[key]


auth_rate_limiter = InMemoryRateLimiter()


def get_client_ip(request: Request) -> str:
    """Extracts client IP safely; ignores X-Forwarded-For unless TRUST_PROXY_HEADERS is enabled."""
    if settings.TRUST_PROXY_HEADERS:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "127.0.0.1"
