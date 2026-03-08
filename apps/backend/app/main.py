from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.logging import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    setup_logging()
    print(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    yield
    # Shutdown
    print("Shutting down...")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    redirect_slashes=False,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Logging middleware
from app.middleware import LoggingMiddleware, RateLimitMiddleware
app.add_middleware(LoggingMiddleware)
app.add_middleware(RateLimitMiddleware)


@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": settings.APP_VERSION}


# Include routers
from app.api import admin, annotations, audit, auth, export, images, projects, stats, tasks, users, ws

app.include_router(auth.router, prefix=f"{settings.API_PREFIX}/auth", tags=["auth"])
app.include_router(projects.router, prefix=f"{settings.API_PREFIX}/projects", tags=["projects"])
app.include_router(tasks.router, prefix=f"{settings.API_PREFIX}/tasks", tags=["tasks"])
app.include_router(images.router, prefix=f"{settings.API_PREFIX}/images", tags=["images"])
app.include_router(annotations.router, prefix=f"{settings.API_PREFIX}/annotations", tags=["annotations"])
app.include_router(export.router, prefix=f"{settings.API_PREFIX}/export", tags=["export"])
app.include_router(audit.router, prefix=f"{settings.API_PREFIX}/audit", tags=["audit"])
app.include_router(stats.router, prefix=f"{settings.API_PREFIX}/stats", tags=["stats"])
app.include_router(users.router, prefix=f"{settings.API_PREFIX}/users", tags=["users"])
app.include_router(admin.router, prefix=f"{settings.API_PREFIX}/admin/registration-requests", tags=["admin"])

# WebSocket router (no prefix)
app.include_router(ws.router)
