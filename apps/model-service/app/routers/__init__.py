"""Routers module."""

from app.routers.predict import router as predict_router
from app.routers.models import router as models_router
from app.routers.metrics import router as metrics_router

__all__ = ["predict_router", "models_router", "metrics_router"]
