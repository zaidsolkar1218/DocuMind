from collections import defaultdict
from time import monotonic

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse


class InMemoryRateLimitMiddleware(BaseHTTPMiddleware):
    """Small local-development limiter; production should use Redis-backed limiting."""

    def __init__(self, app, requests_per_minute: int = 120) -> None:
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self._requests: dict[str, list[float]] = defaultdict(list)

    async def dispatch(self, request: Request, call_next):
        if request.url.path in {"/", "/health/live", "/health/ready", "/api/v1/health"}:
            return await call_next(request)
        client = request.client.host if request.client else "unknown"
        key = f"{client}:{request.url.path}"
        now = monotonic()
        window = [stamp for stamp in self._requests[key] if now - stamp < 60]
        if len(window) >= self.requests_per_minute:
            retry_after = max(1, int(60 - (now - window[0])))
            return JSONResponse(status_code=429, content={"error": {"code": "rate_limited", "message": "Too many requests. Please retry later."}}, headers={"Retry-After": str(retry_after)})
        window.append(now)
        self._requests[key] = window
        return await call_next(request)
