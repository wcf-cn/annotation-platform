"""Prometheus metrics endpoint."""

import logging
import time
from contextlib import asynccontextmanager
from typing import Callable

from fastapi import APIRouter, Request, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

from app.core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()

# --- Prometheus Metrics ---

# Request counters
REQUEST_COUNT = Counter(
    "model_service_requests_total",
    "Total number of prediction requests",
    ["method", "endpoint", "status"],
)

# Latency histogram
REQUEST_LATENCY = Histogram(
    "model_service_request_latency_seconds",
    "Request latency in seconds",
    ["method", "endpoint"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0],
)

# Model metrics
MODELS_LOADED = Gauge(
    "model_service_models_loaded",
    "Number of models currently loaded",
)

MODELS_TOTAL = Gauge(
    "model_service_models_total",
    "Total number of registered models",
)

# Prediction metrics
PREDICTIONS_TOTAL = Counter(
    "model_service_predictions_total",
    "Total number of predictions",
    ["model_id", "model_type"],
)

PREDICTION_LATENCY = Histogram(
    "model_service_prediction_latency_seconds",
    "Prediction latency in seconds",
    ["model_id", "model_type"],
    buckets=[0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0],
)

# Model loading metrics
MODEL_LOAD_TIME = Histogram(
    "model_service_model_load_seconds",
    "Time to load a model in seconds",
    ["backend"],
    buckets=[0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0, 120.0],
)

# Error counter
ERRORS_TOTAL = Counter(
    "model_service_errors_total",
    "Total number of errors",
    ["error_type"],
)

# GPU metrics (if available)
GPU_MEMORY_USED = Gauge(
    "model_service_gpu_memory_used_bytes",
    "GPU memory used in bytes",
    ["device"],
)

GPU_MEMORY_TOTAL = Gauge(
    "model_service_gpu_memory_total_bytes",
    "Total GPU memory in bytes",
    ["device"],
)

# Cache metrics
CACHE_SIZE = Gauge(
    "model_service_cache_size_bytes",
    "Size of model cache in bytes",
)

CACHE_FILES = Gauge(
    "model_service_cache_files_total",
    "Number of files in model cache",
)


@router.get("/metrics")
async def metrics():
    """Expose Prometheus metrics."""
    # Update GPU metrics if available
    if settings.use_gpu:
        try:
            import torch

            for i in range(torch.cuda.device_count()):
                device = f"cuda:{i}"
                GPU_MEMORY_USED.labels(device=device).set(
                    torch.cuda.memory_allocated(i)
                )
                GPU_MEMORY_TOTAL.labels(device=device).set(
                    torch.cuda.get_device_properties(i).total_memory
                )
        except Exception as e:
            logger.warning(f"Failed to update GPU metrics: {e}")

    # Update cache metrics
    try:
        from pathlib import Path

        cache_dir = Path(settings.MODEL_CACHE_DIR)
        if cache_dir.exists():
            total_size = sum(f.stat().st_size for f in cache_dir.rglob("*") if f.is_file())
            file_count = sum(1 for f in cache_dir.rglob("*") if f.is_file())
            CACHE_SIZE.set(total_size)
            CACHE_FILES.set(file_count)
    except Exception as e:
        logger.warning(f"Failed to update cache metrics: {e}")

    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )


# --- Middleware helpers ---


def track_request_metrics(request: Request, call_next: Callable):
    """Middleware to track request metrics."""
    start_time = time.time()

    response = call_next(request)

    # Record metrics
    duration = time.time() - start_time
    endpoint = request.url.path
    method = request.method
    status = response.status_code

    REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=status).inc()
    REQUEST_LATENCY.labels(method=method, endpoint=endpoint).observe(duration)

    return response


def record_prediction(model_id: str, model_type: str, duration: float):
    """Record a prediction in metrics."""
    PREDICTIONS_TOTAL.labels(model_id=model_id, model_type=model_type).inc()
    PREDICTION_LATENCY.labels(model_id=model_id, model_type=model_type).observe(duration)


def record_model_load(backend: str, duration: float):
    """Record model loading time."""
    MODEL_LOAD_TIME.labels(backend=backend).observe(duration)


def record_error(error_type: str):
    """Record an error."""
    ERRORS_TOTAL.labels(error_type=error_type).inc()


def update_model_counts(loaded: int, total: int):
    """Update model count gauges."""
    MODELS_LOADED.set(loaded)
    MODELS_TOTAL.set(total)
