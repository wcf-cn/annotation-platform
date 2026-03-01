"""Model storage using MinIO."""

import asyncio
import logging
import os
import re
import shutil
from pathlib import Path
from typing import Optional

from minio import Minio
from minio.error import S3Error

from app.core.config import settings

logger = logging.getLogger(__name__)

# Security: Maximum model file size (10GB)
MAX_MODEL_SIZE = 10 * 1024 * 1024 * 1024

# Security: Allowed characters in object names
SAFE_OBJECT_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9_\-./]+$")


class PathTraversalError(ValueError):
    """Raised when a path traversal attempt is detected."""
    pass


class FileSizeExceededError(ValueError):
    """Raised when file size exceeds the maximum allowed."""
    pass


def validate_object_name(object_name: str) -> str:
    """
    Validate and sanitize object name to prevent path traversal attacks.

    Args:
        object_name: The object name to validate

    Returns:
        Sanitized object name

    Raises:
        PathTraversalError: If the object name contains unsafe characters or patterns
    """
    if not object_name:
        raise PathTraversalError("Object name cannot be empty")

    # Check for path traversal patterns
    if ".." in object_name:
        raise PathTraversalError(
            f"Object name contains path traversal sequence '..': {object_name}"
        )

    if object_name.startswith("/"):
        raise PathTraversalError(
            f"Object name cannot start with '/': {object_name}"
        )

    if object_name.startswith("\\"):
        raise PathTraversalError(
            f"Object name cannot start with '\\': {object_name}"
        )

    # Check for null bytes
    if "\x00" in object_name:
        raise PathTraversalError(
            "Object name contains null byte"
        )

    # Check for allowed characters
    if not SAFE_OBJECT_NAME_PATTERN.match(object_name):
        raise PathTraversalError(
            f"Object name contains disallowed characters. "
            f"Only alphanumeric, underscore, hyphen, dot, and forward slash are allowed: {object_name}"
        )

    # Normalize the path (remove leading/trailing slashes, collapse multiple slashes)
    normalized = re.sub(r"/+", "/", object_name.strip("/"))

    return normalized


def sanitize_cache_filename(object_name: str) -> str:
    """
    Convert object name to a safe cache filename.

    This prevents any possibility of path traversal in the local cache.

    Args:
        object_name: The validated object name

    Returns:
        A safe filename for local cache
    """
    # Use basename to get the final component
    basename = os.path.basename(object_name)

    # Replace any remaining unsafe characters
    safe_name = re.sub(r"[^a-zA-Z0-9_\-\.]", "_", basename)

    # Add a hash suffix to avoid collisions
    import hashlib
    name_hash = hashlib.sha256(object_name.encode()).hexdigest()[:8]

    if safe_name:
        return f"{safe_name}_{name_hash}"
    return f"model_{name_hash}"


class ModelStorage:
    """
    MinIO-based model storage with local caching.

    Features:
    - Upload model files to MinIO
    - Download and cache models locally
    - Version management
    - Automatic cleanup of old cache files
    - Path traversal protection
    - File size validation
    """

    def __init__(self, minio_client: Minio):
        self.client = minio_client
        self.bucket = settings.MINIO_BUCKET
        self.cache_dir = Path(settings.MODEL_CACHE_DIR)

        # Ensure cache directory exists
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _get_cache_path(self, object_name: str) -> Path:
        """
        Get a safe cache path for an object.

        Uses sanitization to prevent path traversal.
        """
        safe_filename = sanitize_cache_filename(object_name)
        return self.cache_dir / safe_filename

    async def upload(
        self,
        file_path: str,
        object_name: Optional[str] = None,
        content_type: str = "application/octet-stream",
    ) -> str:
        """
        Upload a model file to MinIO.

        Args:
            file_path: Local path to the model file
            object_name: Object name in MinIO (defaults to filename)
            content_type: MIME type of the file

        Returns:
            Object name in MinIO

        Raises:
            FileNotFoundError: If the file doesn't exist
            FileSizeExceededError: If the file exceeds MAX_MODEL_SIZE
            PathTraversalError: If the object name is invalid
        """
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"Model file not found: {file_path}")

        # Security: Check file size
        file_size = path.stat().st_size
        if file_size > MAX_MODEL_SIZE:
            raise FileSizeExceededError(
                f"Model file size ({file_size} bytes) exceeds maximum allowed "
                f"({MAX_MODEL_SIZE} bytes)"
            )

        if not object_name:
            object_name = f"models/{path.name}"

        # Security: Validate object name
        object_name = validate_object_name(object_name)

        try:
            # Upload to MinIO (run in thread pool)
            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.client.fput_object(
                    self.bucket,
                    object_name,
                    str(path),
                    content_type=content_type,
                ),
            )

            logger.info(f"Uploaded model to MinIO: {object_name} ({file_size} bytes)")

            return object_name

        except S3Error as e:
            logger.error(f"Failed to upload model to MinIO: {e}")
            raise RuntimeError(f"Failed to upload model: {e}")

    async def download(self, object_name: str) -> str:
        """
        Download a model file from MinIO to local cache.

        Args:
            object_name: Object name in MinIO

        Returns:
            Local path to the cached model file

        Raises:
            PathTraversalError: If the object name is invalid
            FileSizeExceededError: If the file exceeds MAX_MODEL_SIZE
        """
        # Security: Validate object name
        object_name = validate_object_name(object_name)

        # Generate safe local cache path
        cache_path = self._get_cache_path(object_name)

        # Check if already cached
        if cache_path.exists():
            # Verify file integrity by checking size
            try:
                stat = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: self.client.stat_object(self.bucket, object_name),
                )

                # Security: Verify cached file size doesn't exceed limit
                if stat.size > MAX_MODEL_SIZE:
                    logger.warning(
                        f"Cached model exceeds size limit, re-downloading: {object_name}"
                    )
                    cache_path.unlink()
                elif cache_path.stat().st_size == stat.size:
                    logger.info(f"Using cached model: {cache_path}")
                    return str(cache_path)
            except S3Error:
                # If we can't verify, use cached version anyway
                logger.warning(f"Could not verify cached model, using local copy: {cache_path}")
                return str(cache_path)

        # Download to cache
        try:
            # Security: Check remote file size before downloading
            stat = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.client.stat_object(self.bucket, object_name),
            )

            if stat.size > MAX_MODEL_SIZE:
                raise FileSizeExceededError(
                    f"Remote model file size ({stat.size} bytes) exceeds maximum allowed "
                    f"({MAX_MODEL_SIZE} bytes)"
                )

            # Create parent directories
            cache_path.parent.mkdir(parents=True, exist_ok=True)

            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.client.fget_object(
                    self.bucket,
                    object_name,
                    str(cache_path),
                ),
            )

            logger.info(f"Downloaded model to cache: {cache_path}")

            return str(cache_path)

        except S3Error as e:
            logger.error(f"Failed to download model from MinIO: {e}")
            raise RuntimeError(f"Failed to download model: {e}")

    async def delete(self, object_name: str) -> bool:
        """
        Delete a model file from MinIO.

        Args:
            object_name: Object name in MinIO

        Returns:
            True if deleted successfully

        Raises:
            PathTraversalError: If the object name is invalid
        """
        # Security: Validate object name
        object_name = validate_object_name(object_name)

        try:
            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.client.remove_object(self.bucket, object_name),
            )

            # Also remove from local cache
            cache_path = self._get_cache_path(object_name)
            if cache_path.exists():
                cache_path.unlink()

            logger.info(f"Deleted model: {object_name}")

            return True

        except S3Error as e:
            logger.error(f"Failed to delete model from MinIO: {e}")
            return False

    async def exists(self, object_name: str) -> bool:
        """Check if a model file exists in MinIO."""
        try:
            # Security: Validate object name
            object_name = validate_object_name(object_name)

            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.client.stat_object(self.bucket, object_name),
            )
            return True
        except (S3Error, PathTraversalError):
            return False

    async def get_size(self, object_name: str) -> Optional[int]:
        """Get size of a model file in bytes."""
        try:
            # Security: Validate object name
            object_name = validate_object_name(object_name)

            stat = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.client.stat_object(self.bucket, object_name),
            )
            return stat.size
        except (S3Error, PathTraversalError):
            return None

    async def get_url(self, object_name: str, expires: int = 3600) -> str:
        """
        Get a presigned URL for a model file.

        Args:
            object_name: Object name in MinIO
            expires: URL expiration time in seconds

        Returns:
            Presigned URL

        Raises:
            PathTraversalError: If the object name is invalid
        """
        # Security: Validate object name
        object_name = validate_object_name(object_name)

        try:
            url = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.client.presigned_get_object(
                    self.bucket,
                    object_name,
                    expires=expires,
                ),
            )
            return url
        except S3Error as e:
            logger.error(f"Failed to generate presigned URL: {e}")
            raise RuntimeError(f"Failed to generate URL: {e}")

    def clear_cache(self) -> int:
        """
        Clear the local model cache.

        Returns:
            Number of files deleted
        """
        count = 0
        for item in self.cache_dir.iterdir():
            if item.is_file():
                item.unlink()
                count += 1
            elif item.is_dir():
                shutil.rmtree(item)
                count += 1

        logger.info(f"Cleared model cache: {count} items removed")

        return count

    def get_cache_size(self) -> int:
        """Get total size of local cache in bytes."""
        total = 0
        for item in self.cache_dir.rglob("*"):
            if item.is_file():
                total += item.stat().st_size
        return total

    def get_cache_path(self, object_name: str) -> Path:
        """
        Get local cache path for an object.

        Note: This method sanitizes the object name for safe local storage.
        """
        return self._get_cache_path(object_name)

    def is_cached(self, object_name: str) -> bool:
        """Check if a model is cached locally."""
        cache_path = self._get_cache_path(object_name)
        return cache_path.exists()
