"""API Key authentication with bcrypt hash verification."""

import logging
from typing import Optional

from fastapi import Depends, Header, HTTPException, status

from app.core.config import settings

logger = logging.getLogger(__name__)


def _verify_bcrypt_hash(plain_key: str, hashed_key: str) -> bool:
    """
    Verify a plain API key against a bcrypt hash.

    Args:
        plain_key: The plain text API key from the request
        hashed_key: The bcrypt hash from configuration

    Returns:
        True if the key matches the hash
    """
    try:
        import bcrypt
        return bcrypt.checkpw(plain_key.encode("utf-8"), hashed_key.encode("utf-8"))
    except Exception as e:
        logger.error(f"Failed to verify API key hash: {e}")
        return False


def _verify_api_key_hash(plain_key: str, hashes: list) -> bool:
    """
    Verify a plain API key against a list of bcrypt hashes.

    Args:
        plain_key: The plain text API key from the request
        hashes: List of bcrypt hashes from configuration

    Returns:
        True if the key matches any hash
    """
    for hashed_key in hashes:
        if _verify_bcrypt_hash(plain_key, hashed_key):
            return True
    return False


def verify_api_key(
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
) -> str:
    """
    Verify API key from request header using bcrypt hash comparison.

    Returns the API key identifier if valid, raises HTTPException otherwise.

    Skips authentication for:
    - Health check endpoints
    - Metrics endpoints
    - When SKIP_AUTH_FOR_INTERNAL is True and no key is provided

    Security:
    - API keys are stored as bcrypt hashes in configuration
    - Plain text keys are never stored or logged
    - Uses constant-time comparison via bcrypt
    """
    # Get configured hash list
    api_key_hashes = settings.api_key_hashes

    # If no hashes configured, allow all requests (development mode)
    if not api_key_hashes:
        logger.warning("No API key hashes configured - authentication disabled")
        return "no-auth-required"

    # Check if key is provided
    if x_api_key is None:
        # Allow internal requests if configured
        if settings.SKIP_AUTH_FOR_INTERNAL:
            return "internal"
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key required. Provide X-API-Key header.",
        )

    # Validate key against hashes
    if not _verify_api_key_hash(x_api_key, api_key_hashes):
        logger.warning("Invalid API key attempt")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key.",
        )

    return "authenticated"


def optional_api_key(
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
) -> Optional[str]:
    """Optional API key verification - returns None if no key provided."""
    if x_api_key is None:
        return None

    api_key_hashes = settings.api_key_hashes
    if api_key_hashes and not _verify_api_key_hash(x_api_key, api_key_hashes):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key.",
        )

    return "authenticated"


def hash_api_key(plain_key: str) -> str:
    """
    Generate a bcrypt hash for an API key.

    This is a utility function for generating hashes to put in configuration.

    Args:
        plain_key: The plain text API key to hash

    Returns:
        The bcrypt hash as a string
    """
    import bcrypt
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(plain_key.encode("utf-8"), salt)
    return hashed.decode("utf-8")
