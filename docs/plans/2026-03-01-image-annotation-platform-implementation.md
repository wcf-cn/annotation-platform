# Image Annotation Platform Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a complete image annotation platform supporting bounding box, polygon, keypoint, and classification annotations with LLM and private model pre-annotation capabilities.

**Architecture:** Monorepo structure with frontend (React + Vite), backend (FastAPI), and model-service (inference) apps. PostgreSQL for data, Redis for caching/queues, MinIO for object storage.

**Tech Stack:** Python 3.11+, FastAPI, SQLAlchemy 2.0, React 18, TypeScript, Konva.js, Celery, PostgreSQL, Redis, MinIO

---

## Phase 1: Foundation (Weeks 1-4)

### Task 1: Project Initialization

**Files:**
- Create: `annotation-platform/`
- Create: `annotation-platform/.gitignore`
- Create: `annotation-platform/README.md`
- Create: `annotation-platform/Makefile`

**Step 1: Create project root directory**

```bash
mkdir -p annotation-platform
cd annotation-platform
git init
```

**Step 2: Create .gitignore**

```gitignore
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg
.venv/
venv/
ENV/

# Node
node_modules/
npm-debug.log*
yarn-debug.log*
yarn-error.log*
.pnpm-debug.log*

# Build outputs
apps/frontend/dist/
apps/backend/.pytest_cache/

# IDE
.idea/
.vscode/
*.swp
*.swo
*~

# Environment
.env
.env.local
.env.*.local

# OS
.DS_Store
Thumbs.db

# Logs
*.log
logs/

# Uploaded files (development)
uploads/
models/

# Test coverage
htmlcov/
.coverage
.coverage.*
coverage.xml
*.cover
```

**Step 3: Create README.md**

```markdown
# Image Annotation Platform

Enterprise-grade image annotation platform supporting:
- Bounding Box annotations
- Polygon/Segmentation annotations
- Keypoint annotations
- Classification labels

## Features

- Multi-user collaboration
- Task management and assignment
- Review workflow
- LLM Vision API pre-annotation
- Private model pre-annotation
- Multiple export formats (YOLO, COCO, VOC)

## Quick Start

```bash
# Install dependencies
make install

# Start development servers
make dev
```

## Project Structure

```
annotation-platform/
├── apps/
│   ├── frontend/         # React + TypeScript frontend
│   ├── backend/          # FastAPI backend
│   └── model-service/    # Model inference service
├── packages/
│   └── shared-types/     # Shared TypeScript types
├── infra/
│   └── docker/           # Docker configurations
└── docs/                 # Documentation
```
```

**Step 4: Create Makefile**

```makefile
.PHONY: install dev test clean

install:
	cd apps/frontend && pnpm install
	cd apps/backend && pip install -r requirements.txt
	cd apps/model-service && pip install -r requirements.txt

dev:
	docker-compose -f infra/docker/docker-compose.yml up -d
	cd apps/backend && uvicorn app.main:app --reload &
	cd apps/frontend && pnpm dev

test:
	cd apps/backend && pytest
	cd apps/frontend && pnpm test

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name "node_modules" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
```

**Step 5: Initial commit**

```bash
git add .
git commit -m "chore: initialize project structure"
```

---

### Task 2: Backend Project Setup

**Files:**
- Create: `apps/backend/requirements.txt`
- Create: `apps/backend/pyproject.toml`
- Create: `apps/backend/app/__init__.py`
- Create: `apps/backend/app/main.py`
- Create: `apps/backend/app/core/__init__.py`
- Create: `apps/backend/app/core/config.py`

**Step 1: Create backend directory structure**

```bash
mkdir -p apps/backend/app/{api,models,schemas,services,core,workers}
mkdir -p apps/backend/tests
```

**Step 2: Create requirements.txt**

```text
# Web Framework
fastapi==0.109.0
uvicorn[standard]==0.27.0
python-multipart==0.0.6

# Database
sqlalchemy==2.0.25
asyncpg==0.29.0
alembic==1.13.1

# Validation
pydantic==2.5.3
pydantic-settings==2.1.0
email-validator==2.1.0

# Authentication
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4

# Async & Tasks
celery==5.3.6
redis==5.0.1

# Storage
minio==7.2.3
boto3==1.34.34

# Image Processing
Pillow==10.2.0
python-magic==0.4.27

# Utilities
python-dotenv==1.0.0
httpx==0.26.0

# Development
pytest==7.4.4
pytest-asyncio==0.23.3
pytest-cov==4.1.0
ruff==0.1.13
black==24.1.1
```

**Step 3: Create pyproject.toml**

```toml
[project]
name = "annotation-backend"
version = "0.1.0"
description = "Image Annotation Platform Backend"
requires-python = ">=3.11"

[tool.ruff]
line-length = 100
select = ["E", "F", "W", "I", "N", "UP", "ANN", "B", "C4", "SIM"]
ignore = ["ANN101", "ANN102"]

[tool.black]
line-length = 100

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

**Step 4: Create core config**

```python
# apps/backend/app/core/config.py
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Image Annotation Platform"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True

    # API
    API_PREFIX: str = "/api"
    CORS_ORIGINS: List[str] = ["http://localhost:5173"]

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/annotation"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # MinIO / S3
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "annotations"
    MINIO_SECURE: bool = False

    # JWT
    JWT_SECRET_KEY: str = "your-super-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Storage
    UPLOAD_DIR: str = "uploads"

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
```

**Step 5: Create main.py**

```python
# apps/backend/app/main.py
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    yield
    # Shutdown
    print("Shutting down...")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": settings.APP_VERSION}


# Include routers (to be added)
# from app.api import auth, users, projects, tasks, annotations, reviews, data, models
# app.include_router(auth.router, prefix=f"{settings.API_PREFIX}/auth", tags=["auth"])
```

**Step 6: Test backend starts**

```bash
cd apps/backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Expected: Server starts at http://localhost:8000

**Step 7: Commit**

```bash
git add apps/backend/
git commit -m "feat(backend): initialize FastAPI project structure"
```

---

### Task 3: Database Configuration

**Files:**
- Create: `apps/backend/app/core/database.py`
- Create: `apps/backend/alembic.ini`
- Create: `apps/backend/alembic/env.py`
- Create: `apps/backend/alembic/versions/.gitkeep`

**Step 1: Write test for database connection**

```python
# apps/backend/tests/test_database.py
import pytest
from sqlalchemy import text

from app.core.database import async_session_maker


@pytest.mark.asyncio
async def test_database_connection():
    async with async_session_maker() as session:
        result = await session.execute(text("SELECT 1"))
        assert result.scalar() == 1
```

**Step 2: Run test to verify it fails**

```bash
cd apps/backend
pytest tests/test_database.py -v
```

Expected: FAIL - module not found

**Step 3: Create database.py**

```python
# apps/backend/app/core/database.py
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base

from app.core.config import settings

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True,
)

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)

Base = declarative_base()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
```

**Step 4: Run test to verify it passes**

```bash
# Start PostgreSQL first (via Docker)
docker run -d --name annotation-db -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=annotation -p 5432:5432 postgres:15

# Run test
pytest tests/test_database.py -v
```

Expected: PASS

**Step 5: Initialize Alembic**

```bash
cd apps/backend
alembic init alembic
```

**Step 6: Configure alembic/env.py**

```python
# apps/backend/alembic/env.py (key parts)
import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from app.core.config import settings
from app.core.database import Base
# Import all models here
from app.models import user, team, project, task, image, annotation, label, review, model

config = context.config
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL.replace("+asyncpg", ""))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

**Step 7: Commit**

```bash
git add apps/backend/app/core/database.py apps/backend/alembic/ apps/backend/alembic.ini
git commit -m "feat(backend): add database configuration and alembic setup"
```

---

### Task 4: User Model and Authentication

**Files:**
- Create: `apps/backend/app/models/__init__.py`
- Create: `apps/backend/app/models/user.py`
- Create: `apps/backend/app/models/team.py`
- Create: `apps/backend/app/schemas/user.py`
- Create: `apps/backend/app/core/security.py`
- Create: `apps/backend/app/api/auth.py`

**Step 1: Write test for user creation**

```python
# apps/backend/tests/test_user_model.py
import pytest
from sqlalchemy import select

from app.core.database import async_session_maker
from app.models.user import User
from app.core.security import get_password_hash, verify_password


@pytest.mark.asyncio
async def test_create_user():
    async with async_session_maker() as session:
        user = User(
            username="testuser",
            email="test@example.com",
            password_hash=get_password_hash("password123"),
            role="annotator",
        )
        session.add(user)
        await session.commit()

        result = await session.execute(select(User).where(User.username == "testuser"))
        saved_user = result.scalar_one()

        assert saved_user.username == "testuser"
        assert saved_user.email == "test@example.com"
        assert verify_password("password123", saved_user.password_hash)
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_user_model.py -v
```

Expected: FAIL - module not found

**Step 3: Create user model**

```python
# apps/backend/app/models/user.py
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.team import Team


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="annotator")
    team_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("teams.id", ondelete="SET NULL")
    )
    status: Mapped[str] = mapped_column(String(20), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    team: Mapped[Optional["Team"]] = relationship("Team", back_populates="members")

    def __repr__(self) -> str:
        return f"<User {self.username}>"
```

**Step 4: Create team model**

```python
# apps/backend/app/models/team.py
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    leader_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    members: Mapped[List["User"]] = relationship("User", back_populates="team")
    leader: Mapped[Optional["User"]] = relationship(
        "User", foreign_keys=[leader_id], back_populates="led_teams"
    )

    def __repr__(self) -> str:
        return f"<Team {self.name}>"
```

**Step 5: Update User model for bidirectional relationship**

```python
# Add to app/models/user.py after the team relationship
led_teams: Mapped[List["Team"]] = relationship(
    "Team", foreign_keys="Team.leader_id", back_populates="leader"
)
```

**Step 6: Create models __init__.py**

```python
# apps/backend/app/models/__init__.py
from app.models.team import Team
from app.models.user import User

__all__ = ["User", "Team"]
```

**Step 7: Create security module**

```python
# apps/backend/app/core/security.py
from datetime import datetime, timedelta
from typing import Any, Optional

from jose import jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(subject: str | Any, expires_delta: Optional[timedelta] = None) -> str:
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode = {"exp": expire, "sub": str(subject), "type": "access"}
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def create_refresh_token(subject: str | Any) -> str:
    expire = datetime.utcnow() + timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode = {"exp": expire, "sub": str(subject), "type": "refresh"}
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except jwt.JWTError:
        return None
```

**Step 8: Create user schemas**

```python
# apps/backend/app/schemas/user.py
import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr


class UserBase(BaseModel):
    username: str
    email: EmailStr
    role: str = "annotator"


class UserCreate(UserBase):
    password: str
    team_id: Optional[uuid.UUID] = None


class UserUpdate(BaseModel):
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    role: Optional[str] = None
    team_id: Optional[uuid.UUID] = None
    status: Optional[str] = None


class UserResponse(UserBase):
    id: uuid.UUID
    team_id: Optional[uuid.UUID] = None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    username: str
    password: str
```

**Step 9: Run test to verify it passes**

```bash
pytest tests/test_user_model.py -v
```

Expected: PASS

**Step 10: Create auth API**

```python
# apps/backend/app/api/auth.py
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_password_hash,
    verify_password,
)
from app.models.user import User
from app.schemas.user import Token, UserCreate, UserResponse

router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_PREFIX}/auth/login")


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_token(token)
    if payload is None or payload.get("type") != "access":
        raise credentials_exception

    user_id = payload.get("sub")
    if user_id is None:
        raise credentials_exception

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise credentials_exception

    return user


@router.post("/register", response_model=UserResponse)
async def register(
    user_in: UserCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    # Check if username exists
    result = await db.execute(select(User).where(User.username == user_in.username))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Username already registered")

    # Check if email exists
    result = await db.execute(select(User).where(User.email == user_in.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        username=user_in.username,
        email=user_in.email,
        password_hash=get_password_hash(user_in.password),
        role=user_in.role,
        team_id=user_in.team_id,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@router.post("/login", response_model=Token)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    result = await db.execute(select(User).where(User.username == form_data.username))
    user = result.scalar_one_or_none()

    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if user.status != "active":
        raise HTTPException(status_code=400, detail="Inactive user")

    return {
        "access_token": create_access_token(user.id),
        "refresh_token": create_refresh_token(user.id),
    }


@router.post("/refresh", response_model=Token)
async def refresh_token(
    refresh_token: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    payload = decode_token(refresh_token)
    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user or user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user",
        )

    return {
        "access_token": create_access_token(user.id),
        "refresh_token": create_refresh_token(user.id),
    }


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    return current_user
```

**Step 11: Register router in main.py**

```python
# Add to apps/backend/app/main.py
from app.api import auth

app.include_router(auth.router, prefix=f"{settings.API_PREFIX}/auth", tags=["auth"])
```

**Step 12: Commit**

```bash
git add apps/backend/app/models/ apps/backend/app/schemas/ apps/backend/app/core/security.py apps/backend/app/api/auth.py apps/backend/app/main.py apps/backend/tests/test_user_model.py
git commit -m "feat(backend): add user model and authentication API"
```

---

### Task 5: Database Migration

**Files:**
- Create: `apps/backend/alembic/versions/001_initial.py`

**Step 1: Create initial migration**

```bash
cd apps/backend
alembic revision --autogenerate -m "initial tables"
```

**Step 2: Run migration**

```bash
alembic upgrade head
```

**Step 3: Verify tables created**

```bash
psql -h localhost -U postgres -d annotation -c "\dt"
```

Expected: Tables `users` and `teams` exist

**Step 4: Commit**

```bash
git add apps/backend/alembic/versions/
git commit -m "feat(backend): add initial database migration"
```

---

### Task 6: Frontend Project Setup

**Files:**
- Create: `apps/frontend/package.json`
- Create: `apps/frontend/vite.config.ts`
- Create: `apps/frontend/tsconfig.json`
- Create: `apps/frontend/index.html`
- Create: `apps/frontend/src/main.tsx`
- Create: `apps/frontend/src/App.tsx`

**Step 1: Create frontend directory**

```bash
mkdir -p apps/frontend/src
```

**Step 2: Create package.json**

```json
{
  "name": "annotation-frontend",
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview",
    "lint": "eslint src --ext ts,tsx --report-unused-disable-directives --max-warnings 0",
    "test": "vitest"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.22.0",
    "axios": "^1.6.5",
    "zustand": "^4.5.0",
    "@tanstack/react-query": "^5.17.0",
    "konva": "^9.3.0",
    "react-konva": "^18.2.10",
    "antd": "^5.13.0",
    "socket.io-client": "^4.6.1"
  },
  "devDependencies": {
    "@types/react": "^18.2.48",
    "@types/react-dom": "^18.2.18",
    "@typescript-eslint/eslint-plugin": "^6.19.1",
    "@typescript-eslint/parser": "^6.19.1",
    "@vitejs/plugin-react": "^4.2.1",
    "eslint": "^8.56.0",
    "eslint-plugin-react-hooks": "^4.6.0",
    "eslint-plugin-react-refresh": "^0.4.5",
    "typescript": "^5.3.3",
    "vite": "^5.0.12",
    "vitest": "^1.2.0"
  }
}
```

**Step 3: Create vite.config.ts**

```typescript
// apps/frontend/vite.config.ts
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
```

**Step 4: Create tsconfig.json**

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "baseUrl": ".",
    "paths": {
      "@/*": ["src/*"]
    }
  },
  "include": ["src"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
```

**Step 5: Create tsconfig.node.json**

```json
{
  "compilerOptions": {
    "composite": true,
    "skipLibCheck": true,
    "module": "ESNext",
    "moduleResolution": "bundler",
    "allowSyntheticDefaultImports": true
  },
  "include": ["vite.config.ts"]
}
```

**Step 6: Create index.html**

```html
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <link rel="icon" type="image/svg+xml" href="/vite.svg" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Image Annotation Platform</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

**Step 7: Create main.tsx**

```typescript
// apps/frontend/src/main.tsx
import React from 'react'
import ReactDOM from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter } from 'react-router-dom'
import { ConfigProvider } from 'antd'
import App from './App'
import './index.css'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
})

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <ConfigProvider
        theme={{
          token: {
            colorPrimary: '#1890ff',
          },
        }}
      >
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </ConfigProvider>
    </QueryClientProvider>
  </React.StrictMode>,
)
```

**Step 8: Create App.tsx**

```typescript
// apps/frontend/src/App.tsx
import { Routes, Route, Navigate } from 'react-router-dom'

function App() {
  return (
    <div className="app">
      <Routes>
        <Route path="/login" element={<div>Login Page</div>} />
        <Route path="/dashboard" element={<div>Dashboard</div>} />
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </div>
  )
}

export default App
```

**Step 9: Create basic CSS**

```css
/* apps/frontend/src/index.css */
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial,
    sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

.app {
  min-height: 100vh;
}
```

**Step 10: Install dependencies and test**

```bash
cd apps/frontend
pnpm install
pnpm dev
```

Expected: Frontend runs at http://localhost:5173

**Step 11: Commit**

```bash
git add apps/frontend/
git commit -m "feat(frontend): initialize React + Vite project"
```

---

### Task 7: Docker Compose Setup

**Files:**
- Create: `infra/docker/docker-compose.yml`
- Create: `infra/docker/Dockerfile.backend`
- Create: `infra/docker/Dockerfile.frontend`
- Create: `infra/docker/nginx/nginx.conf`

**Step 1: Create docker-compose.yml**

```yaml
# infra/docker/docker-compose.yml
version: '3.8'

services:
  postgres:
    image: postgres:15
    container_name: annotation-db
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: annotation
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    container_name: annotation-redis
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  minio:
    image: minio/minio
    container_name: annotation-minio
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: minioadmin
      MINIO_ROOT_PASSWORD: minioadmin
    ports:
      - "9000:9000"
      - "9001:9001"
    volumes:
      - minio_data:/data

volumes:
  postgres_data:
  redis_data:
  minio_data:
```

**Step 2: Create backend Dockerfile**

```dockerfile
# infra/docker/Dockerfile.backend
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY apps/backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY apps/backend/ .

# Run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Step 3: Create frontend Dockerfile**

```dockerfile
# infra/docker/Dockerfile.frontend
FROM node:20-alpine as builder

WORKDIR /app

COPY apps/frontend/package.json apps/frontend/pnpm-lock.yaml ./
RUN npm install -g pnpm && pnpm install

COPY apps/frontend/ .
RUN pnpm build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY infra/docker/nginx/nginx.conf /etc/nginx/nginx.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

**Step 4: Create nginx.conf**

```nginx
# infra/docker/nginx/nginx.conf
events {
    worker_connections 1024;
}

http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;

    upstream backend {
        server backend:8000;
    }

    server {
        listen 80;

        location / {
            root /usr/share/nginx/html;
            index index.html;
            try_files $uri $uri/ /index.html;
        }

        location /api {
            proxy_pass http://backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        }

        location /docs {
            proxy_pass http://backend;
        }

        location /openapi.json {
            proxy_pass http://backend;
        }
    }
}
```

**Step 5: Test Docker services**

```bash
cd infra/docker
docker-compose up -d
docker-compose ps
```

Expected: All services running

**Step 6: Commit**

```bash
git add infra/docker/
git commit -m "feat: add Docker Compose configuration"
```

---

## Phase 2: Core Features (Weeks 5-10)

### Task 8: Project Model and API

**Files:**
- Create: `apps/backend/app/models/project.py`
- Create: `apps/backend/app/models/label.py`
- Create: `apps/backend/app/schemas/project.py`
- Create: `apps/backend/app/api/projects.py`

**Step 1: Write test for project creation**

```python
# apps/backend/tests/test_project_model.py
import pytest
import uuid
from sqlalchemy import select

from app.core.database import async_session_maker
from app.models.user import User
from app.models.project import Project
from app.core.security import get_password_hash


@pytest.mark.asyncio
async def test_create_project():
    async with async_session_maker() as session:
        # Create a user first
        user = User(
            username="project_test",
            email="project_test@example.com",
            password_hash=get_password_hash("password"),
            role="manager",
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        # Create project
        project = Project(
            name="Test Project",
            description="A test project",
            annotation_types=["bbox", "classification"],
            label_schema={"categories": [{"name": "cat"}, {"name": "dog"}]},
            creator_id=user.id,
        )
        session.add(project)
        await session.commit()

        result = await session.execute(select(Project).where(Project.name == "Test Project"))
        saved_project = result.scalar_one()

        assert saved_project.name == "Test Project"
        assert "bbox" in saved_project.annotation_types
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_project_model.py -v
```

Expected: FAIL - module not found

**Step 3: Create project model**

```python
# apps/backend/app/models/project.py
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any, List, Optional

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.task import Task
    from app.models.label import LabelCategory


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    annotation_types: Mapped[List[str]] = mapped_column(
        ARRAY(String(50)), nullable=False
    )
    label_schema: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    creator_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE")
    )
    status: Mapped[str] = mapped_column(String(20), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    creator: Mapped["User"] = relationship("User", back_populates="projects")
    tasks: Mapped[List["Task"]] = relationship("Task", back_populates="project", cascade="all, delete-orphan")
    label_categories: Mapped[List["LabelCategory"]] = relationship(
        "LabelCategory", back_populates="project", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Project {self.name}>"
```

**Step 4: Create label model**

```python
# apps/backend/app/models/label.py
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any, List, Optional

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.project import Project


class LabelCategory(Base):
    __tablename__ = "label_categories"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE")
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)  # bbox, polygon, keypoint, classification
    color: Mapped[str] = mapped_column(String(7), default="#FF0000")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="label_categories")
    labels: Mapped[List["Label"]] = relationship("Label", back_populates="category", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<LabelCategory {self.name}>"


class Label(Base):
    __tablename__ = "labels"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("label_categories.id", ondelete="CASCADE")
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    color: Mapped[Optional[str]] = mapped_column(String(7))
    attributes: Mapped[Optional[dict[str, Any]]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    category: Mapped["LabelCategory"] = relationship("LabelCategory", back_populates="labels")

    def __repr__(self) -> str:
        return f"<Label {self.name}>"
```

**Step 5: Update models __init__.py**

```python
# apps/backend/app/models/__init__.py
from app.models.label import Label, LabelCategory
from app.models.project import Project
from app.models.team import Team
from app.models.user import User

__all__ = ["User", "Team", "Project", "LabelCategory", "Label"]
```

**Step 6: Run test to verify it passes**

```bash
pytest tests/test_project_model.py -v
```

Expected: PASS

**Step 7: Create project schemas**

```python
# apps/backend/app/schemas/project.py
import uuid
from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel


class LabelCreate(BaseModel):
    name: str
    color: Optional[str] = None
    attributes: Optional[dict[str, Any]] = None


class LabelCategoryCreate(BaseModel):
    name: str
    type: str
    color: str = "#FF0000"
    labels: List[LabelCreate] = []


class LabelCategoryResponse(BaseModel):
    id: uuid.UUID
    name: str
    type: str
    color: str
    created_at: datetime

    class Config:
        from_attributes = True


class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    annotation_types: List[str]
    label_schema: dict[str, Any]


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    annotation_types: Optional[List[str]] = None
    label_schema: Optional[dict[str, Any]] = None
    status: Optional[str] = None


class ProjectResponse(ProjectBase):
    id: uuid.UUID
    creator_id: uuid.UUID
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProjectDetailResponse(ProjectResponse):
    label_categories: List[LabelCategoryResponse] = []
```

**Step 8: Create project API**

```python
# apps/backend/app/api/projects.py
import uuid
from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.auth import get_current_user
from app.core.database import get_db
from app.models.label import Label, LabelCategory
from app.models.project import Project
from app.models.user import User
from app.schemas.project import (
    LabelCategoryCreate,
    LabelCategoryResponse,
    ProjectCreate,
    ProjectDetailResponse,
    ProjectResponse,
    ProjectUpdate,
)

router = APIRouter()


@router.get("/", response_model=List[ProjectResponse])
async def list_projects(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    skip: int = 0,
    limit: int = 20,
) -> List[Project]:
    result = await db.execute(
        select(Project)
        .order_by(Project.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()


@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_in: ProjectCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Project:
    if current_user.role not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    project = Project(
        **project_in.model_dump(),
        creator_id=current_user.id,
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectDetailResponse)
async def get_project(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Project:
    result = await db.execute(
        select(Project)
        .options(selectinload(Project.label_categories))
        .where(Project.id == project_id)
    )
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: uuid.UUID,
    project_in: ProjectUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Project:
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if current_user.role not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    update_data = project_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(project, field, value)

    await db.commit()
    await db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if current_user.role not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    await db.delete(project)
    await db.commit()


@router.post("/{project_id}/labels", response_model=LabelCategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_label_category(
    project_id: uuid.UUID,
    category_in: LabelCategoryCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> LabelCategory:
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if current_user.role not in ["admin", "manager"]:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    category = LabelCategory(
        project_id=project_id,
        name=category_in.name,
        type=category_in.type,
        color=category_in.color,
    )
    db.add(category)
    await db.flush()

    for label_data in category_in.labels:
        label = Label(
            category_id=category.id,
            name=label_data.name,
            color=label_data.color,
            attributes=label_data.attributes,
        )
        db.add(label)

    await db.commit()
    await db.refresh(category)
    return category
```

**Step 9: Register router in main.py**

```python
# Add to apps/backend/app/main.py
from app.api import auth, projects

app.include_router(projects.router, prefix=f"{settings.API_PREFIX}/projects", tags=["projects"])
```

**Step 10: Create new migration**

```bash
cd apps/backend
alembic revision --autogenerate -m "add project and label tables"
alembic upgrade head
```

**Step 11: Commit**

```bash
git add apps/backend/app/models/ apps/backend/app/schemas/ apps/backend/app/api/projects.py apps/backend/app/main.py apps/backend/tests/test_project_model.py apps/backend/alembic/versions/
git commit -m "feat(backend): add project model and API"
```

---

## Summary

This plan covers Phase 1 (Foundation) tasks. Subsequent phases would follow the same detailed structure:

**Phase 2 (Core Features):**
- Task Model and API
- Image Model and Storage
- Annotation Workbench (Canvas)
- Annotation Tools (Bbox, Polygon, Keypoint, Classification)
- Annotation Inheritance
- Review Workflow

**Phase 3 (Data & Models):**
- Data Import/Export
- Model Inference Service
- Pre-annotation Pipeline
- Model Management UI

**Phase 4 (Enhancements):**
- Statistics Dashboard
- WebSocket Notifications
- Audit Logging
- Quality Analysis

**Phase 5 (Deployment):**
- Production Docker Setup
- Nginx Configuration
- Monitoring (Prometheus/Grafana)
- Performance Optimization
- Security Hardening
