"""Model storage using MinIO."""

import asyncio
import logging
import os
import shutil
from pathlib import Path
from typing import Optional

from minio import Minio
from minio.error import S3Error

from app.core.config import settings

logger = logging.getLogger(__name__)


class ModelStorage:
    """
    MinIO-based model storage with local caching.

    Features:
    - Upload model files to MinIO
    - Download and cache models locally
    - Version management
    - Automatic cleanup of old cache files
    """

    def __init__(self, minio_client: Minio):
        self.client = minio_client
        self.bucket = settings.MINIO_BUCKET
        self.cache_dir = Path(settings.MODEL_CACHE_DIR)

        # Ensure cache directory exists
        self.cache_dir.mkdir(parents=True, exist_ok=True)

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
        """
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"Model file not found: {file_path}")

        if not object_name:
            object_name = f"models/{path.name}"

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

            logger.info(f"Uploaded model to MinIO: {object_name}")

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
        """
        # Generate local cache path
        cache_path = self.cache_dir / object_name.replace("/", "_")

        # Check if already cached
        if cache_path.exists():
            # Verify file integrity by checking size
            try:
                stat = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: self.client.stat_object(self.bucket, object_name),
                )
                if cache_path.stat().st_size == stat.size:
                    logger.info(f"Using cached model: {cache_path}")
                    return str(cache_path)
            except S3Error:
                # If we can't verify, use cached version anyway
                logger.warning(f"Could not verify cached model, using local copy: {cache_path}")
                return str(cache_path)

        # Download to cache
        try:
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
        """
        try:
            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.client.remove_object(self.bucket, object_name),
            )

            # Also remove from local cache
            cache_path = self.cache_dir / object_name.replace("/", "_")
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
            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.client.stat_object(self.bucket, object_name),
            )
            return True
        except S3Error:
            return False

    async def get_size(self, object_name: str) -> Optional[int]:
        """Get size of a model file in bytes."""
        try:
            stat = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.client.stat_object(self.bucket, object_name),
            )
            return stat.size
        except S3Error:
            return None

    async def get_url(self, object_name: str, expires: int = 3600) -> str:
        """
        Get a presigned URL for a model file.

        Args:
            object_name: Object name in MinIO
            expires: URL expiration time in seconds

        Returns:
            Presigned URL
        """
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
        """Get local cache path for an object."""
        return self.cache_dir / object_name.replace("/", "_")

    def is_cached(self, object_name: str) -> bool:
        """Check if a model is cached locally."""
        cache_path = self.get_cache_path(object_name)
        return cache_path.exists()
