"""API Key authentication."""

from typing import Optional

from fastapi import Depends, Header, HTTPException, status

from app.core.config import settings


def verify_api_key(
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
) -> str:
    """
    Verify API key from request header.

    Returns the API key if valid, raises HTTPException otherwise.

    Skips authentication for:
    - Health check endpoints
    - Metrics endpoints
    - When SKIP_AUTH_FOR_INTERNAL is True and no key is provided
    """
    # Get valid keys
    valid_keys = settings.valid_api_keys

    # If no keys configured, allow all requests
    if not valid_keys:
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

    # Validate key
    if x_api_key not in valid_keys:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key.",
        )

    return x_api_key


def optional_api_key(
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
) -> Optional[str]:
    """Optional API key verification - returns None if no key provided."""
    if x_api_key is None:
        return None

    valid_keys = settings.valid_api_keys
    if valid_keys and x_api_key not in valid_keys:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key.",
        )

    return x_api_key
