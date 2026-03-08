# CODEBUDDY.md

This file provides guidance to CodeBuddy Code when working with code in this repository.

## 项目概述

企业级图像标注平台，采用微服务架构，支持 Bounding Box、Polygon、Keypoint 和分类标注。

## 常用开发命令

### 安装依赖

```bash
make install
```

或分别安装：
```bash
cd apps/frontend && pnpm install
cd apps/backend && pip install -r requirements.txt
cd apps/model-service && pip install -r requirements.txt
```

### 开发服务器

```bash
make dev                    # 启动所有服务（Docker + 后端 + 前端）
```

分别启动：
```bash
# 先启动基础设施
docker-compose -f infra/docker/docker-compose.yml up -d

# 后端 (在 apps/backend 目录)
uvicorn app.main:app --reload --port 8000

# 前端 (在 apps/frontend 目录)
pnpm dev
```

### 测试

```bash
make test                   # 运行所有测试

# 后端单元测试
cd apps/backend && pytest

# 后端单个测试文件
cd apps/backend && pytest tests/unit/test_auth.py

# 后端单个测试函数
cd apps/backend && pytest tests/unit/test_auth.py::test_login -v

# 后端测试覆盖率
cd apps/backend && pytest --cov=app tests/

# 前端测试
cd apps/frontend && pnpm test
```

### Lint 和格式化

```bash
# 前端
cd apps/frontend && pnpm lint

# 后端
cd apps/backend && ruff check .
cd apps/backend && black .
cd apps/backend && ruff check . --fix  # 自动修复
```

### 数据库迁移

```bash
cd apps/backend

# 生成迁移文件
alembic revision --autogenerate -m "description"

# 执行迁移
alembic upgrade head

# 回滚
alembic downgrade -1
```

### 构建

```bash
# 前端构建
cd apps/frontend && pnpm build

# Docker 构建
docker-compose -f infra/docker/docker-compose.yml build
```

## 项目结构

```
apps/
├── frontend/           # React + TypeScript 前端 (端口 5173)
├── backend/            # FastAPI 主后端服务 (端口 8000)
└── model-service/      # 模型推理服务 (端口 8001)

infra/docker/           # Docker Compose 配置
```

## 技术栈

**前端**: React 18, TypeScript, Vite, Zustand (状态管理), TanStack Query (服务端状态), Ant Design, Konva (Canvas 标注)

**后端**: FastAPI, SQLAlchemy (async), PostgreSQL, Redis, Celery, MinIO, Alembic

**模型服务**: FastAPI, PyTorch, ONNX Runtime, OpenAI SDK, Anthropic SDK

## 架构要点

### 后端分层架构

```
app/api/        # FastAPI 路由和依赖注入
app/services/   # 业务逻辑层
app/models/     # SQLAlchemy ORM 模型
app/schemas/    # Pydantic 数据模型
app/core/       # 配置、数据库连接、安全、日志
app/workers/    # Celery 异步任务
```

### 前端结构

```
src/api/        # Axios API 客户端（自动注入 JWT token）
src/components/ # React 组件（canvas/ 包含标注画布组件）
src/pages/      # 页面组件
src/stores/     # Zustand 状态存储
src/hooks/      # 自定义 Hooks（如 useWebSocket）
src/types/      # TypeScript 类型定义
```

### 认证机制

- JWT 双 Token（Access + Refresh）
- Access Token 有效期 30 分钟，Refresh Token 7 天
- 前端 API 客户端自动注入 Authorization header

### 权限角色

`admin` > `manager` > `reviewer` > `annotator`

权限检查通过 `app/api/deps.py` 中的 `require_admin()`, `require_manager()` 等依赖注入实现。

### 数据模型关系

```
Project ─┬─ Label (标注类别)
         ├─ Task ─ TaskImage ─ Image ─ Annotation
         └─ (creator: User)

User ──── Team
```

## 开发环境配置

后端环境变量通过 `.env` 文件配置（参见 `app/core/config.py`）：

- `DATABASE_URL`: PostgreSQL 连接字符串
- `REDIS_URL`: Redis 连接字符串
- `MINIO_*`: MinIO 对象存储配置
- `JWT_SECRET_KEY`: JWT 密钥（生产环境必须修改）

前端开发服务器通过 Vite proxy 将 `/api` 请求代理到后端 `http://localhost:8000`。

## 端口分配

| 服务 | 端口 |
|------|------|
| Frontend | 5173 |
| Backend | 8000 |
| Model Service | 8001 |
| PostgreSQL | 5432 |
| Redis | 6379 |
| MinIO API | 9000 |
| MinIO Console | 9001 |
