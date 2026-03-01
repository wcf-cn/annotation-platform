"""Redis connection management with connection pooling."""

import logging
from typing import Optional

import redis.asyncio as redis
from redis.asyncio.connection import ConnectionPool

from app.core.config import settings

logger = logging.getLogger(__name__)

_redis_client: Optional[redis.Redis] = None
_connection_pool: Optional[ConnectionPool] = None


async def get_redis() -> redis.Redis:
    """
    Get Redis client instance (singleton pattern).

    Uses a connection pool with the following configuration:
    - max_connections: Maximum number of connections in the pool
    - socket_keepalive: Enable TCP keepalive to detect dead connections
    - socket_connect_timeout: Timeout for establishing connections
    - socket_timeout: Timeout for socket operations
    """
    global _redis_client, _connection_pool

    if _redis_client is None:
        # Create connection pool with secure defaults
        _connection_pool = ConnectionPool.from_url(
            settings.REDIS_URL,
            max_connections=50,
            socket_keepalive=True,
            socket_connect_timeout=5.0,
            socket_timeout=10.0,
            encoding="utf-8",
            decode_responses=True,
        )

        _redis_client = redis.Redis(connection_pool=_connection_pool)

        logger.info(
            f"Redis connection pool created: "
            f"max_connections=50, socket_keepalive=True, connect_timeout=5s"
        )

    return _redis_client


async def close_redis():
    """Close Redis connection and release connection pool."""
    global _redis_client, _connection_pool

    if _redis_client:
        await _redis_client.close()
        _redis_client = None
        logger.info("Redis client closed")

    if _connection_pool:
        await _connection_pool.disconnect()
        _connection_pool = None
        logger.info("Redis connection pool released")


async def get_redis_pool_info() -> dict:
    """
    Get information about the Redis connection pool.

    Returns:
        Dictionary with pool statistics
    """
    global _connection_pool

    if _connection_pool is None:
        return {"status": "not_initialized"}

    return {
        "status": "active",
        "max_connections": _connection_pool.max_connections,
        "connection_kwargs": {
            k: str(v) if not isinstance(v, (str, int, float, bool, type(None))) else v
            for k, v in _connection_pool.connection_kwargs.items()
            if k in ["host", "port", "db", "socket_timeout", "socket_connect_timeout"]
        },
    }
