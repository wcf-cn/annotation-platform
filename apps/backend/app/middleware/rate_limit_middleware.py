"""Rate limiting middleware."""

from typing import Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings
from app.core.logging import get_logger
from app.core.rate_limit import get_rate_limiter

logger = get_logger(__name__)

# Paths to skip rate limiting
SKIP_PATHS = {
    "/health",
    "/docs",
    "/openapi.json",
    "/redoc",
}


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware for rate limiting requests."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip rate limiting for certain paths
        if request.url.path in SKIP_PATHS:
            return await call_next(request)

        # Skip if rate limiting is disabled
        if not settings.RATE_LIMIT_ENABLED:
            return await call_next(request)

        # Get rate limiter
        rate_limiter = await get_rate_limiter()

        # Get user info from request state (set by auth middleware if authenticated)
        user_id = getattr(request.state, "user_id", None)
        user_role = getattr(request.state, "user_role", None)

        # Check rate limit
        is_allowed, rate_info = await rate_limiter.check_rate_limit(
            request=request,
            user_id=user_id,
            user_role=user_role,
        )

        # Add rate limit headers to all responses
        if not is_allowed:
            logger.warning(
                f"Rate limit exceeded for {rate_info.get('ip_address')}",
                extra={
                    "ip_address": rate_info.get("ip_address"),
                    "user_id": user_id,
                    "limit": rate_info.get("limit"),
                    "path": request.url.path,
                }
            )

            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Too many requests. Please try again later.",
                    "retry_after": rate_info.get("reset", 60),
                },
                headers={
                    "X-RateLimit-Limit": str(rate_info.get("limit", 0)),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(rate_info.get("reset", 60)),
                    "Retry-After": str(rate_info.get("reset", 60)),
                }
            )

        # Process request
        response = await call_next(request)

        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(rate_info.get("limit", 0))
        response.headers["X-RateLimit-Remaining"] = str(rate_info.get("remaining", 0))
        response.headers["X-RateLimit-Reset"] = str(rate_info.get("reset", 60))

        return response
