"""MinIO client management."""

from typing import Optional

from minio import Minio

from app.core.config import settings


_minio_client: Optional[Minio] = None


def get_minio_client() -> Minio:
    """Get MinIO client instance (singleton pattern)."""
    global _minio_client
    if _minio_client is None:
        _minio_client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
        )
    return _minio_client


async def ensure_bucket_exists():
    """Ensure the models bucket exists in MinIO."""
    client = get_minio_client()
    bucket_name = settings.MINIO_BUCKET
    if not client.bucket_exists(bucket_name):
        client.make_bucket(bucket_name)
