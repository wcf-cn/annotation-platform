"""Rate limiting using Redis sliding window algorithm."""

import time
from typing import Optional, Tuple

import redis.asyncio as redis
from fastapi import Request

from app.core.config import settings


class RateLimiter:
    """
    Rate limiter using Redis sliding window algorithm.

    Supports both IP-based and user-based rate limiting.
    """

    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.enabled = settings.RATE_LIMIT_ENABLED

        # Rate limits per role (requests per minute)
        self.role_limits = {
            "admin": settings.RATE_LIMIT_ADMIN,
            "manager": settings.RATE_LIMIT_MANAGER,
            "reviewer": settings.RATE_LIMIT_REVIEWER,
            "annotator": settings.RATE_LIMIT_ANNOTATOR,
        }
        self.default_limit = settings.RATE_LIMIT_DEFAULT

    def _get_limit_for_role(self, role: Optional[str]) -> int:
        """Get rate limit for a user role."""
        if role and role in self.role_limits:
            return self.role_limits[role]
        return self.default_limit

    def _get_key(self, identifier: str, prefix: str = "rate_limit") -> str:
        """Generate Redis key for rate limiting."""
        return f"{prefix}:{identifier}"

    async def is_allowed(
        self,
        identifier: str,
        limit: int,
        window_seconds: int = 60,
    ) -> Tuple[bool, int, int]:
        """
        Check if request is allowed using sliding window.

        Args:
            identifier: Unique identifier (IP or user ID)
            limit: Maximum requests allowed in window
            window_seconds: Time window in seconds

        Returns:
            Tuple of (is_allowed, current_count, remaining)
        """
        if not self.enabled:
            return True, 0, limit

        key = self._get_key(identifier)
        now = time.time()
        window_start = now - window_seconds

        # Use Redis pipeline for atomic operations
        async with self.redis.pipeline() as pipe:
            # Remove old entries outside the window
            await pipe.zremrangebyscore(key, 0, window_start)
            # Count current entries
            await pipe.zcard(key)
            # Add current request
            await pipe.zadd(key, {str(now): now})
            # Set expiry
            await pipe.expire(key, window_seconds + 1)

            results = await pipe.execute()

        current_count = results[1]
        remaining = max(0, limit - current_count - 1)

        return current_count < limit, current_count + 1, remaining

    async def check_rate_limit(
        self,
        request: Request,
        user_id: Optional[str] = None,
        user_role: Optional[str] = None,
    ) -> Tuple[bool, dict]:
        """
        Check rate limit for a request.

        Uses both IP and user ID for rate limiting:
        - Anonymous users: IP-based only
        - Authenticated users: Both IP and user-based

        Args:
            request: FastAPI request object
            user_id: Authenticated user ID
            user_role: Authenticated user role

        Returns:
            Tuple of (is_allowed, rate_limit_info)
        """
        if not self.enabled:
            return True, {"limit": 0, "remaining": 0, "reset": 60}

        # Get client IP
        ip_address = self._get_client_ip(request)

        # Get rate limit based on role
        limit = self._get_limit_for_role(user_role)

        # Check IP-based rate limit
        ip_allowed, ip_count, ip_remaining = await self.is_allowed(
            identifier=f"ip:{ip_address}",
            limit=limit,
        )

        rate_limit_info = {
            "limit": limit,
            "remaining": ip_remaining,
            "reset": 60,
            "ip_address": ip_address,
        }

        if not ip_allowed:
            return False, rate_limit_info

        # If user is authenticated, also check user-based rate limit
        if user_id:
            user_allowed, user_count, user_remaining = await self.is_allowed(
                identifier=f"user:{user_id}",
                limit=limit,
            )

            rate_limit_info["remaining"] = min(ip_remaining, user_remaining)

            if not user_allowed:
                return False, rate_limit_info

        return True, rate_limit_info

    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP address from request."""
        # Check for X-Forwarded-For header (proxy)
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()

        # Check for X-Real-IP header
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip

        # Fall back to client host
        if request.client:
            return request.client.host

        return "unknown"

    async def reset(self, identifier: str) -> None:
        """Reset rate limit for an identifier."""
        key = self._get_key(identifier)
        await self.redis.delete(key)


# Global rate limiter instance
_rate_limiter: Optional[RateLimiter] = None


async def get_rate_limiter() -> RateLimiter:
    """Get or create rate limiter instance."""
    global _rate_limiter

    if _rate_limiter is None:
        redis_client = redis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
        )
        _rate_limiter = RateLimiter(redis_client)

    return _rate_limiter
