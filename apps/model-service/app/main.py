"""Main FastAPI application for Model Inference Service."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.minio import ensure_bucket_exists, get_minio_client
from app.core.redis import close_redis, get_redis
from app.model_manager import get_model_manager
from app.routers import metrics_router, models_router, predict_router
from app.routers.predict import set_model_manager

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"GPU enabled: {settings.use_gpu}")
    logger.info(f"Debug mode: {settings.DEBUG}")

    # Initialize connections
    try:
        # Test Redis connection
        redis = await get_redis()
        await redis.ping()
        logger.info("Redis connection established")

        # Ensure MinIO bucket exists
        await ensure_bucket_exists()
        logger.info(f"MinIO bucket '{settings.MINIO_BUCKET}' ready")

        # Initialize model manager
        model_manager = get_model_manager()
        await model_manager.initialize()
        set_model_manager(model_manager)
        logger.info(f"Model manager initialized with {len(model_manager.loaded_models)} models")

    except Exception as e:
        logger.error(f"Failed to initialize: {e}")
        raise

    yield

    # Shutdown
    logger.info("Shutting down...")

    # Shutdown model manager
    model_manager = get_model_manager()
    await model_manager.shutdown()

    # Close Redis connection
    await close_redis()

    logger.info("Shutdown complete")


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Model Inference Service for Image Annotation Platform",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Health check endpoints (no auth required) ---


@app.get("/health", tags=["health"])
async def health_check() -> dict:
    """Basic health check endpoint."""
    redis_connected = False
    minio_connected = False
    models_loaded = 0

    try:
        redis = await get_redis()
        await redis.ping()
        redis_connected = True
    except Exception:
        pass

    try:
        minio_client = get_minio_client()
        minio_connected = minio_client.bucket_exists(settings.MINIO_BUCKET)
    except Exception:
        pass

    try:
        model_manager = get_model_manager()
        models_loaded = len(model_manager.loaded_models)
    except Exception:
        pass

    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "gpu_enabled": settings.use_gpu,
        "redis_connected": redis_connected,
        "minio_connected": minio_connected,
        "models_loaded": models_loaded,
    }


@app.get("/ready", tags=["health"])
async def readiness_check() -> dict:
    """Readiness check endpoint (checks all dependencies)."""
    checks = {}

    # Check Redis
    try:
        redis = await get_redis()
        await redis.ping()
        checks["redis"] = {"status": "healthy"}
    except Exception as e:
        checks["redis"] = {"status": "unhealthy", "error": str(e)}

    # Check MinIO
    try:
        minio_client = get_minio_client()
        if minio_client.bucket_exists(settings.MINIO_BUCKET):
            checks["minio"] = {"status": "healthy"}
        else:
            checks["minio"] = {"status": "unhealthy", "error": "Bucket not found"}
    except Exception as e:
        checks["minio"] = {"status": "unhealthy", "error": str(e)}

    # Determine overall status
    all_healthy = all(c.get("status") == "healthy" for c in checks.values())

    return {
        "status": "ready" if all_healthy else "not_ready",
        "checks": checks,
    }


# --- Include routers ---

app.include_router(
    predict_router,
    prefix=f"{settings.API_PREFIX}/predict",
    tags=["prediction"],
)

app.include_router(
    models_router,
    prefix=f"{settings.API_PREFIX}/models",
    tags=["models"],
)

app.include_router(
    metrics_router,
    tags=["metrics"],
)


# --- Request logging middleware ---


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests."""
    import time

    start_time = time.time()

    response = await call_next(request)

    duration = time.time() - start_time
    logger.debug(
        f"{request.method} {request.url.path} - "
        f"status={response.status_code} duration={duration:.3f}s"
    )

    return response


# --- Exception handlers ---


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)

    return Response(
        content=f'{{"detail": "Internal server error: {str(exc)}"}}',
        status_code=500,
        media_type="application/json",
    )
