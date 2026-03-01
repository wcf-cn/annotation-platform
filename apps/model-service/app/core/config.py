"""Core configuration for model service."""

from functools import lru_cache
from typing import List, Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # App
    APP_NAME: str = "Model Inference Service"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False

    # API
    API_PREFIX: str = "/api/v1"

    # Redis (shared)
    REDIS_URL: str = "redis://localhost:6379/1"

    # MinIO (shared)
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "models"
    MINIO_SECURE: bool = False

    # Local cache
    MODEL_CACHE_DIR: str = "/tmp/model_cache"

    # Auth
    API_KEY_HASHES: str = ""  # Comma-separated bcrypt hashes of API keys
    SKIP_AUTH_FOR_INTERNAL: bool = True

    # GPU
    GPU_ENABLED: bool = False
    GPU_DEVICE_ID: int = 0

    # LLM
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""

    # Inference
    MAX_BATCH_SIZE: int = 10
    MAX_IMAGE_SIZE: int = 4096  # Max dimension in pixels
    REQUEST_TIMEOUT: int = 60  # Seconds

    # Model registry
    MODEL_KEY_PREFIX: str = "model:"
    MODEL_LIST_KEY: str = "models:registered"

    class Config:
        env_file = ".env"
        case_sensitive = True

    @property
    def api_key_hashes(self) -> List[str]:
        """Parse API key hashes from comma-separated string."""
        if not self.API_KEY_HASHES:
            return []
        return [h.strip() for h in self.API_KEY_HASHES.split(",") if h.strip()]

    @property
    def use_gpu(self) -> bool:
        """Check if GPU should be used."""
        if not self.GPU_ENABLED:
            return False
        try:
            import torch
            return torch.cuda.is_available()
        except ImportError:
            return False


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
