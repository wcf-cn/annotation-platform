# 图像标注系统设计文档

> 创建日期: 2026-03-01

## 一、项目概述

### 1.1 项目背景

企业内部 AI 团队需要一个在线图像数据标注系统，支持上百人的标注团队协作工作。

### 1.2 核心需求

| 维度 | 需求 |
|------|------|
| 标注类型 | 矩形框、多边形、分类标签、关键点 |
| 使用场景 | 企业内部 AI 团队 |
| 部署环境 | 公有云 (AWS/阿里云) |
| 核心特性 | LLM Vision API 预标注 + 私有模型预标注 |
| 数据规模 | <1万张 / 100人并发 |
| 交付周期 | 4-6个月企业级系统 |

### 1.3 技术方案

**方案选择**: 全自研系统

**理由**:
- 完全可控，可针对业务定制
- 架构灵活，易于扩展
- LLM 和私有模型集成自由度高
- 与公司现有训练架构深度集成

---

## 二、系统架构

```
┌──────────────────────────────────────────────────────────────────────────┐
│                           图像标注系统架构                                 │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │
│  │   标注员    │  │   审核员    │  │   管理员    │  │  数据分析师  │    │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘    │
│         │                │                │                │            │
│         ▼                ▼                ▼                ▼            │
│  ┌────────────────────────────────────────────────────────────────┐    │
│  │                    前端 (React + TypeScript)                     │    │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐  │    │
│  │  │标注工作台│ │任务管理 │ │审核中心 │ │数据看板 │ │系统设置 │  │    │
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘  │    │
│  └────────────────────────────────────────────────────────────────┘    │
│                                    │                                     │
│                          ┌────────┴────────┐                            │
│                          ▼                 ▼                            │
│  ┌─────────────────────────────┐ ┌─────────────────────────────┐       │
│  │      API Gateway (Nginx)    │ │      WebSocket Server       │       │
│  │    (负载均衡 / 限流 / SSL)   │ │    (实时通知 / 协作状态)     │       │
│  └──────────────┬──────────────┘ └──────────────┬──────────────┘       │
│                 │                               │                       │
│                 ▼                               ▼                       │
│  ┌────────────────────────────────────────────────────────────────┐    │
│  │                   后端服务 (FastAPI + Python)                    │    │
│  │  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐  │    │
│  │  │ 用户服务   │ │ 任务服务   │ │ 标注服务   │ │ 审核服务   │  │    │
│  │  └────────────┘ └────────────┘ └────────────┘ └────────────┘  │    │
│  │  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐  │    │
│  │  │ 数据服务   │ │ 导入导出   │ │ 统计分析   │ │ 存储服务   │  │    │
│  │  └────────────┘ └────────────┘ └────────────┘ └────────────┘  │    │
│  └────────────────────────────────────────────────────────────────┘    │
│                                    │                                     │
│         ┌──────────────────────────┼──────────────────────────┐        │
│         ▼                          ▼                          ▼        │
│  ┌─────────────┐          ┌─────────────┐          ┌─────────────┐    │
│  │ PostgreSQL  │          │    Redis    │          │    MinIO    │    │
│  │  (主数据库)  │          │ (缓存/队列) │          │(对象存储)   │    │
│  └─────────────┘          └─────────────┘          └─────────────┘    │
│                                                                          │
│  ┌────────────────────────────────────────────────────────────────┐    │
│  │                    模型推理服务 (独立部署)                        │    │
│  │  ┌──────────────────┐         ┌──────────────────┐             │    │
│  │  │  LLM Vision API  │         │  私有模型服务     │             │    │
│  │  │  (GPT-4V/Claude) │         │  (.pt/.onnx)     │             │    │
│  │  └──────────────────┘         └──────────────────┘             │    │
│  └────────────────────────────────────────────────────────────────┘    │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## 三、核心模块设计

### 3.1 用户与权限模块

```
┌─────────────────────────────────────────────────────────┐
│                    用户与权限模型                         │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌─────────────┐         ┌─────────────┐              │
│  │    User     │────────▶│    Role     │              │
│  ├─────────────┤         ├─────────────┤              │
│  │ id          │         │ id          │              │
│  │ username    │         │ name        │              │
│  │ email       │         │ permissions │              │
│  │ password    │         └─────────────┘              │
│  │ role_id     │                                       │
│  │ team_id     │         ┌─────────────┐              │
│  │ status      │────────▶│    Team     │              │
│  │ created_at  │         ├─────────────┤              │
│  └─────────────┘         │ id          │              │
│                          │ name        │              │
│                          │ leader_id   │              │
│                          │ created_at  │              │
│                          └─────────────┘              │
│                                                         │
│  角色定义:                                               │
│  ┌────────────┬──────────────────────────────────────┐ │
│  │ 角色       │ 权限                                  │ │
│  ├────────────┼──────────────────────────────────────┤ │
│  │ admin      │ 全部权限 + 系统配置                    │ │
│  │ manager    │ 项目管理 + 人员管理 + 数据导出         │ │
│  │ reviewer   │ 审核标注 + 退回修改 + 质量统计         │ │
│  │ annotator  │ 标注任务 + 查看个人统计                │ │
│  └────────────┴──────────────────────────────────────┘ │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### 3.2 项目与任务管理模块

```
┌─────────────────────────────────────────────────────────┐
│                    项目与任务模型                         │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌─────────────┐         ┌─────────────┐              │
│  │   Project   │────────▶│    Task     │              │
│  ├─────────────┤ 1:N     ├─────────────┤              │
│  │ id          │         │ id          │              │
│  │ name        │         │ project_id  │              │
│  │ description │         │ name        │              │
│  │ annotation_ │         │ type        │ ← bbox/polygon/classification/keypoint
│  │   types[]   │         │ status      │ ← pending/in_progress/completed/reviewed
│  │ label_schema│         │ priority    │              │
│  │ creator_id  │         │ assignee_id │              │
│  │ created_at  │         │ due_date    │              │
│  └─────────────┘         │ created_at  │              │
│         │                └─────────────┘              │
│         │                       │                      │
│         │ 1:N                   │ 1:N                  │
│         ▼                       ▼                      │
│  ┌─────────────┐         ┌─────────────┐              │
│  │DatasetBatch │         │   Image     │              │
│  ├─────────────┤         ├─────────────┤              │
│  │ id          │         │ id          │              │
│  │ project_id  │         │ task_id     │              │
│  │ name        │         │ filename    │              │
│  │ source_type │         │ storage_url │              │
│  │ status      │         │ width/height│              │
│  │ image_count │         │ status      │ ← pending/labeled/reviewed/rejected
│  └─────────────┘         │ assignee_id │              │
│                          │ pre_annotate│ ← 预标注模型ID
│                          └─────────────┘              │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### 3.3 标注数据模型

```
┌─────────────────────────────────────────────────────────┐
│                    标注数据模型                           │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌─────────────┐                                       │
│  │  Annotation │                                       │
│  ├─────────────┤                                       │
│  │ id          │                                       │
│  │ image_id    │                                       │
│  │ annotator_id│                                       │
│  │ type        │ ← bbox/polygon/keypoint/classification
│  │ data        │ ← JSON: 具体标注数据                   │
│  │ label_id    │                                       │
│  │ attributes  │ ← JSON: 额外属性                       │
│  │ is_reviewed │                                       │
│  │ reviewer_id │                                       │
│  │ created_at  │                                       │
│  │ updated_at  │                                       │
│  └─────────────┘                                       │
│                                                         │
│  标注数据格式示例:                                       │
│  ┌────────────────────────────────────────────────────┐│
│  │ Bounding Box:                                      ││
│  │ { "x": 100, "y": 150, "width": 200, "height": 300 }││
│  │                                                    ││
│  │ Polygon:                                           ││
│  │ { "points": [[x1,y1], [x2,y2], ...] }             ││
│  │                                                    ││
│  │ Keypoints:                                         ││
│  │ { "points": [{"x":x,"y":y,"label":"nose"}, ...] } ││
│  │                                                    ││
│  │ Classification:                                    ││
│  │ { "labels": ["cat", "indoor"], "confidence": 0.95 }││
│  └────────────────────────────────────────────────────┘│
│                                                         │
│  ┌─────────────┐         ┌─────────────┐              │
│  │    Label    │         │LabelCategory│              │
│  ├─────────────┤         ├─────────────┤              │
│  │ id          │         │ id          │              │
│  │ name        │         │ project_id  │              │
│  │ category_id │────────▶│ name        │              │
│  │ color       │         │ type        │              │
│  │ attributes  │         └─────────────┘              │
│  └─────────────┘                                       │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

---

## 四、标注工作流程

```
┌──────────────────────────────────────────────────────────────────────────┐
│                          标注工作流程                                     │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌────────┐│
│  │ 创建项目 │───▶│ 上传数据 │───▶│ 创建任务 │───▶│ 分配任务 │───▶│预标注  ││
│  │ (管理员) │    │ (管理员) │    │ (管理员) │    │ (管理员) │    │(可选)  ││
│  └─────────┘    └─────────┘    └─────────┘    └─────────┘    └───┬────┘│
│                                                                   │     │
│                                                                   ▼     │
│  ┌─────────────────────────────────────────────────────────────────────┐│
│  │                         标注循环                                     ││
│  │                                                                     ││
│  │    ┌──────────┐      ┌──────────┐      ┌──────────┐               ││
│  │    │  待标注   │─────▶│  标注中   │─────▶│ 待审核   │               ││
│  │    │ (pending)│      │(labeling)│      │(review)  │               ││
│  │    └──────────┘      └──────────┘      └────┬─────┘               ││
│  │                                             │                      ││
│  │                          ┌──────────────────┴──────────────────┐   ││
│  │                          ▼                                     ▼   ││
│  │                   ┌──────────┐                          ┌──────────┐│
│  │                   │  已通过   │                          │  已退回   ││
│  │                   │(approved)│                          │(rejected)││
│  │                   └────┬─────┘                          └────┬─────┘│
│  │                        │                                     │      ││
│  │                        ▼                                     │      ││
│  │                 ┌──────────┐                                 │      ││
│  │                 │  已完成   │◀────────────────────────────────┘      ││
│  │                 │(completed)│     标注员修改后重新提交               ││
│  │                 └──────────┘                                        ││
│  │                                                                      ││
│  └─────────────────────────────────────────────────────────────────────┘│
│                                                                          │
│  状态流转规则:                                                           │
│  ├── pending → labeling:  标注员领取任务                                 │
│  ├── labeling → review:   标注员提交标注                                 │
│  ├── review → approved:   审核员通过                                     │
│  ├── review → rejected:   审核员退回 (附带退回原因)                       │
│  ├── rejected → labeling: 标注员重新编辑                                 │
│  └── approved → completed: 批量确认完成                                  │
│                                                                          │
│  任务分配策略:                                                           │
│  ├── 手动分配:     管理员指定标注员                                       │
│  ├── 自动分配:     按负载均衡分配 (标注员当前任务数)                       │
│  ├── 抢占模式:     标注员从任务池自主领取                                 │
│  └── 团队分配:     按团队划分任务，团队内抢占                             │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## 五、模型服务架构

```
┌──────────────────────────────────────────────────────────────────────────┐
│                        模型推理服务架构                                   │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌────────────────────────────────────────────────────────────────────┐ │
│  │                      Model Inference Service                        │ │
│  │  ┌──────────────────────────────────────────────────────────────┐  │ │
│  │  │                    FastAPI Application                        │  │ │
│  │  │  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐  │  │ │
│  │  │  │ /predict       │  │ /batch_predict │  │ /models        │  │  │ │
│  │  │  │ 单张图片推理    │  │ 批量预标注     │  │ 模型管理       │  │  │ │
│  │  │  └────────────────┘  └────────────────┘  └────────────────┘  │  │ │
│  │  └──────────────────────────────────────────────────────────────┘  │ │
│  │                              │                                      │ │
│  │                              ▼                                      │ │
│  │  ┌──────────────────────────────────────────────────────────────┐  │ │
│  │  │                    Model Router (路由层)                      │  │ │
│  │  │   根据模型类型/名称，路由到对应的推理引擎                        │  │ │
│  │  └──────────────────────────────────────────────────────────────┘  │ │
│  │                              │                                      │ │
│  │            ┌─────────────────┼─────────────────┐                   │ │
│  │            ▼                 ▼                 ▼                   │ │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐            │ │
│  │  │LLM Adapter   │  │ONNX Runtime  │  │Torch Backend │            │ │
│  │  │ GPT-4V       │  │ .onnx 模型   │  │ .pt 模型     │            │ │
│  │  │ Claude Vision│  │              │  │              │            │ │
│  │  │ Gemini Vision│  │              │  │              │            │ │
│  │  └──────────────┘  └──────────────┘  └──────────────┘            │ │
│  └────────────────────────────────────────────────────────────────────┘ │
│                                                                          │
│  预标注流程:                                                             │
│  ├── 1. 管理员选择图片批次 + 选择模型                                    │
│  ├── 2. 系统创建预标注任务 → Celery 异步队列                            │
│  ├── 3. Worker 从 MinIO 读取图片 → 调用模型推理                         │
│  ├── 4. 推理结果存入 annotation 表 (标记为 pre_annotated)                │
│  ├── 5. 标注员打开图片时，预标注结果自动加载                             │
│  └── 6. 标注员确认/修改后，状态变更为 labeled                            │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## 六、标注继承功能

```
┌──────────────────────────────────────────────────────────────────────────┐
│                        标注继承功能设计                                   │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  使用场景:                                                               │
│  ├── 视频帧标注: 连续帧之间目标位置变化小                                │
│  ├── 连拍图片: 同一场景多张照片                                          │
│  └── 相似图片: 相机固定位置的监控画面                                    │
│                                                                          │
│  功能描述:                                                               │
│  标注员可将上一张图片的全部标注复制到当前图片，然后微调位置/属性          │
│  避免重复绘制相同目标，大幅提升连续图片标注效率                           │
│                                                                          │
│  实现方式:                                                               │
│  ├── 继承上一张 (快捷键 T): 复制上一张图片的所有标注到当前图片           │
│  ├── 智能偏移 (可选): 检测图片间目标移动，自动微调位置                   │
│  └── 部分继承: 支持只继承特定标签的标注                                  │
│                                                                          │
│  状态可视化:                                                             │
│  ├── [继承]: 黄色边框 / 黄色标签                                         │
│  ├── [继承+已调整]: 绿色边框 / 正常颜色                                  │
│  └── [新建]: 默认颜色                                                    │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## 七、API 设计

### 7.1 核心接口列表

| 模块 | 方法 | 路径 | 描述 |
|------|------|------|------|
| 认证 | POST | /api/auth/login | 登录 |
| 认证 | POST | /api/auth/logout | 登出 |
| 认证 | POST | /api/auth/refresh | 刷新 Token |
| 用户 | GET | /api/users | 获取用户列表 |
| 用户 | POST | /api/users | 创建用户 |
| 项目 | GET | /api/projects | 获取项目列表 |
| 项目 | POST | /api/projects | 创建项目 |
| 项目 | POST | /api/projects/{id}/labels | 创建标签定义 |
| 任务 | GET | /api/tasks | 获取任务列表 |
| 任务 | POST | /api/tasks | 创建任务 |
| 任务 | POST | /api/tasks/{id}/claim | 认领任务 |
| 图片 | POST | /api/images/upload | 上传图片 |
| 图片 | GET | /api/images/{id}/file | 获取图片文件 |
| 标注 | GET | /api/annotations | 获取标注列表 |
| 标注 | POST | /api/annotations | 创建标注 |
| 标注 | POST | /api/annotations/batch | 批量创建标注 |
| 标注 | POST | /api/annotations/inherit | 继承上一张标注 |
| 审核 | GET | /api/reviews/pending | 获取待审核列表 |
| 审核 | POST | /api/reviews/{image_id}/approve | 通过审核 |
| 审核 | POST | /api/reviews/{image_id}/reject | 退回修改 |
| 数据 | POST | /api/data/import | 导入数据集 |
| 数据 | POST | /api/data/export | 导出标注数据 |
| 模型 | GET | /api/models | 获取可用模型列表 |
| 模型 | POST | /api/models/{id}/pre-annotate | 批量预标注 |
| 统计 | GET | /api/statistics/overview | 系统概览 |

### 7.2 WebSocket 接口

| 方向 | 事件 | 描述 |
|------|------|------|
| 客户端→服务端 | join_task | 加入任务房间 |
| 客户端→服务端 | cursor_move | 同步鼠标位置 |
| 服务端→客户端 | task_update | 任务状态更新 |
| 服务端→客户端 | annotation_update | 实时标注同步 |
| 服务端→客户端 | review_result | 审核结果通知 |

---

## 八、数据库 Schema

```sql
-- 用户表
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username        VARCHAR(50) UNIQUE NOT NULL,
    email           VARCHAR(255) UNIQUE NOT NULL,
    password_hash   VARCHAR(255) NOT NULL,
    role            VARCHAR(20) NOT NULL DEFAULT 'annotator',
    team_id         UUID REFERENCES teams(id),
    status          VARCHAR(20) DEFAULT 'active',
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 团队表
CREATE TABLE teams (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(100) NOT NULL,
    leader_id       UUID REFERENCES users(id),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 项目表
CREATE TABLE projects (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(200) NOT NULL,
    description     TEXT,
    annotation_types VARCHAR(50)[] NOT NULL,
    label_schema    JSONB NOT NULL,
    creator_id      UUID REFERENCES users(id),
    status          VARCHAR(20) DEFAULT 'active',
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 任务表
CREATE TABLE tasks (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID REFERENCES projects(id) NOT NULL,
    name            VARCHAR(200) NOT NULL,
    description     TEXT,
    type            VARCHAR(50) NOT NULL,
    status          VARCHAR(20) DEFAULT 'pending',
    priority        INTEGER DEFAULT 0,
    assignee_id     UUID REFERENCES users(id),
    due_date        TIMESTAMP,
    total_images    INTEGER DEFAULT 0,
    completed_images INTEGER DEFAULT 0,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 图片表
CREATE TABLE images (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id         UUID REFERENCES tasks(id) NOT NULL,
    filename        VARCHAR(255) NOT NULL,
    original_name   VARCHAR(255),
    storage_path    VARCHAR(500) NOT NULL,
    width           INTEGER,
    height          INTEGER,
    file_size       BIGINT,
    status          VARCHAR(20) DEFAULT 'pending',
    assignee_id     UUID REFERENCES users(id),
    pre_annotated    BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 标签类别表
CREATE TABLE label_categories (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID REFERENCES projects(id) NOT NULL,
    name            VARCHAR(100) NOT NULL,
    type            VARCHAR(50) NOT NULL,
    color           VARCHAR(7) DEFAULT '#FF0000',
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 标签表
CREATE TABLE labels (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    category_id     UUID REFERENCES label_categories(id) NOT NULL,
    name            VARCHAR(100) NOT NULL,
    color           VARCHAR(7),
    attributes      JSONB,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 标注表
CREATE TABLE annotations (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    image_id        UUID REFERENCES images(id) NOT NULL,
    annotator_id    UUID REFERENCES users(id) NOT NULL,
    type            VARCHAR(50) NOT NULL,
    label_id        UUID REFERENCES labels(id),
    data            JSONB NOT NULL,
    attributes      JSONB,
    is_pre_annotated BOOLEAN DEFAULT FALSE,
    is_confirmed    BOOLEAN DEFAULT FALSE,
    inherited_from  UUID REFERENCES annotations(id),
    is_adjusted     BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 审核记录表
CREATE TABLE reviews (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    image_id        UUID REFERENCES images(id) NOT NULL,
    reviewer_id     UUID REFERENCES users(id) NOT NULL,
    status          VARCHAR(20) NOT NULL,
    comment         TEXT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 模型注册表
CREATE TABLE models (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(100) NOT NULL,
    type            VARCHAR(50) NOT NULL,
    backend         VARCHAR(50) NOT NULL,
    config          JSONB NOT NULL,
    supported_types VARCHAR(50)[],
    is_active       BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 预标注任务表
CREATE TABLE pre_annotation_jobs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_id        UUID REFERENCES models(id) NOT NULL,
    task_id         UUID REFERENCES tasks(id) NOT NULL,
    status          VARCHAR(20) DEFAULT 'pending',
    total_images    INTEGER,
    processed_images INTEGER DEFAULT 0,
    error_message   TEXT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at    TIMESTAMP
);

-- 索引
CREATE INDEX idx_images_task_id ON images(task_id);
CREATE INDEX idx_images_status ON images(status);
CREATE INDEX idx_annotations_image_id ON annotations(image_id);
CREATE INDEX idx_annotations_annotator_id ON annotations(annotator_id);
CREATE INDEX idx_tasks_project_id ON tasks(project_id);
CREATE INDEX idx_tasks_assignee_id ON tasks(assignee_id);
```

---

## 九、前端页面结构

| 路径 | 页面 | 描述 |
|------|------|------|
| /login | 登录页 | 用户登录 |
| /dashboard | 仪表盘 | 工作量概览、待办事项 |
| /projects | 项目管理 | 项目列表、创建、详情 |
| /tasks | 任务中心 | 我的任务、可领取任务 |
| /annotate/:image_id | 标注工作台 | 核心标注页面 |
| /review | 审核中心 | 待审核列表、审核页面 |
| /data | 数据中心 | 数据导入导出 |
| /admin | 系统管理 | 用户、团队、模型管理 |

### 标注工作台功能

```
┌──────────────────────────────────────────────────────────────────────────┐
│  [Logo]  项目名称 / 任务名称                      [通知] [用户头像 ▼]     │
├──────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐ ┌────────────────────────────────────┐ ┌─────────────┐ │
│  │  缩略图列表  │ │         图片画布区域                │ │  标签面板   │ │
│  │  [img1] ✓   │ │      (Canvas / Konva.js)           │ │ □ person    │ │
│  │  [img2] ✓   │ │   ┌──────────────────────┐        │ │ □ car       │ │
│  │  [img3] ●   │ │   │  标注工具栏           │        │ │ □ dog       │ │
│  │  [img4]     │ │   │  [矩形] [多边形]      │        │ │ ─────────── │ │
│  │  ...        │ │   │  [关键点] [标签]      │        │ │  属性面板   │ │
│  │             │ │   │  [继承上一张 T]       │        │ │             │ │
│  └─────────────┘ └────────────────────────────────────┘ └─────────────┘ │
├──────────────────────────────────────────────────────────────────────────┤
│  [上一张]  3 / 100  [下一张]    [预标注] [保存] [提交审核]               │
│  快捷键: [A]上一张 [D]下一张 [S]保存 [Q]矩形 [W]多边形 [E]关键点 [T]继承  │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## 十、部署架构

```
┌──────────────────────────────────────────────────────────────────────────┐
│                         阿里云/AWS 部署架构                               │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│                          ┌─────────────────┐                            │
│                          │   CDN (OSS)     │                            │
│                          └────────┬────────┘                            │
│                          ┌────────┴────────┐                            │
│                          │   负载均衡器     │                            │
│                          │  (ALB / SLB)    │                            │
│                          └────────┬────────┘                            │
│         ┌─────────────────────────┼─────────────────────────┐           │
│         ▼                         ▼                         ▼           │
│  ┌─────────────┐          ┌─────────────┐          ┌─────────────┐     │
│  │  Nginx Pod  │          │  Nginx Pod  │          │  Nginx Pod  │     │
│  └─────────────┘          └─────────────┘          └─────────────┘     │
│                          ┌────────┴────────┐                            │
│                          │   API Gateway   │                            │
│                          └────────┬────────┘                            │
│         ┌─────────────────────────┼─────────────────────────┐           │
│         ▼                         ▼                         ▼           │
│  ┌─────────────┐          ┌─────────────┐          ┌─────────────┐     │
│  │  FastAPI    │          │  FastAPI    │          │  FastAPI    │     │
│  │  Pod 1      │          │  Pod 2      │          │  Pod 3      │     │
│  └─────────────┘          └─────────────┘          └─────────────┘     │
│         ┌────────────────────────┼────────────────────────┐            │
│         ▼                        ▼                        ▼            │
│  ┌─────────────┐          ┌─────────────┐          ┌─────────────┐     │
│  │  PostgreSQL │          │    Redis    │          │   MinIO     │     │
│  │  (主从)     │          │  (Cluster)  │          │  (OSS/S3)   │     │
│  └─────────────┘          └─────────────┘          └─────────────┘     │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │                      模型推理服务 (独立部署)                       │  │
│  │  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐          │  │
│  │  │   Celery    │    │  GPU Node   │    │  GPU Node   │          │  │
│  │  │   Worker    │───▶│  (ONNX/PT)  │    │  (ONNX/PT)  │          │  │
│  │  └─────────────┘    └─────────────┘    └─────────────┘          │  │
│  │         │                                                      │  │
│  │         ▼                                                      │  │
│  │  ┌─────────────┐                                               │  │
│  │  │ LLM Gateway │  ◀──▶ GPT-4V / Claude Vision                  │  │
│  │  └─────────────┘                                               │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │                         监控与运维                                │  │
│  │  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐          │  │
│  │  │ Prometheus  │    │   Grafana   │    │  日志服务    │          │  │
│  │  └─────────────┘    └─────────────┘    └─────────────┘          │  │
│  └──────────────────────────────────────────────────────────────────┘  │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## 十一、技术选型

### 前端技术栈

| 类别 | 技术选型 |
|------|----------|
| 框架 | React 18 + TypeScript |
| 状态管理 | Zustand + React Query |
| UI 组件库 | Ant Design 5.x 或 Shadcn/ui |
| 标注画布 | Konva.js / react-konva |
| 路由 | React Router v6 |
| HTTP 客户端 | Axios |
| 实时通信 | Socket.io-client |
| 构建工具 | Vite |

### 后端技术栈

| 类别 | 技术选型 |
|------|----------|
| 框架 | FastAPI (Python 3.11+) |
| ORM | SQLAlchemy 2.0 + asyncpg |
| 数据验证 | Pydantic v2 |
| 异步任务 | Celery + Redis |
| 认证 | JWT (python-jose) + OAuth2 |
| 文件存储 | minio-py (S3 兼容) |
| 图片处理 | Pillow |

### 模型服务技术栈

| 类别 | 技术选型 |
|------|----------|
| ONNX 推理 | ONNX Runtime |
| PyTorch 推理 | PyTorch 2.x + TorchScript |
| LLM 接入 | OpenAI SDK / Anthropic SDK |

### 基础设施

| 类别 | 技术选型 |
|------|----------|
| 容器化 | Docker + Docker Compose |
| 编排 | Kubernetes (可选) |
| 反向代理 | Nginx |
| 数据库 | PostgreSQL 15+ |
| 缓存 | Redis 7.x |
| 对象存储 | MinIO / 阿里云 OSS / AWS S3 |
| 监控 | Prometheus + Grafana |

---

## 十二、项目目录结构

```
annotation-platform/
├── apps/
│   ├── frontend/                    # 前端应用
│   │   ├── src/
│   │   │   ├── components/          # 通用组件
│   │   │   ├── pages/               # 页面组件
│   │   │   ├── hooks/               # 自定义 Hooks
│   │   │   ├── stores/              # Zustand 状态
│   │   │   ├── services/            # API 服务
│   │   │   └── types/               # TypeScript 类型
│   │   └── package.json
│   │
│   ├── backend/                     # 后端服务
│   │   ├── app/
│   │   │   ├── api/                 # API 路由
│   │   │   ├── models/              # 数据库模型
│   │   │   ├── schemas/             # Pydantic 模型
│   │   │   ├── services/            # 业务逻辑
│   │   │   ├── core/                # 核心配置
│   │   │   └── workers/             # Celery 任务
│   │   └── requirements.txt
│   │
│   └── model-service/               # 模型推理服务
│       ├── app/
│       │   ├── routers/
│       │   ├── backends/            # 推理后端
│       │   └── main.py
│       └── models/
│
├── packages/
│   └── shared-types/                # 前后端共享类型
│
├── infra/                           # 基础设施配置
│   ├── docker/
│   ├── k8s/
│   └── nginx/
│
├── docs/                            # 文档
└── scripts/                         # 脚本
```

---

## 十三、开发里程碑

### 第一阶段: 基础架构 (第 1-4 周)

- [ ] 项目初始化与目录结构搭建
- [ ] 数据库设计与迁移脚本
- [ ] 后端基础框架 (FastAPI + SQLAlchemy)
- [ ] 用户认证模块 (JWT + 角色权限)
- [ ] 前端基础框架 (React + Vite + 路由)
- [ ] 登录页面与基础布局

### 第二阶段: 核心功能 (第 5-10 周)

- [ ] 项目管理模块 (CRUD + 标签定义)
- [ ] 任务管理模块 (创建/分配/状态流转)
- [ ] 图片上传与存储 (MinIO)
- [ ] 标注工作台 - 基础画布 (Konva.js)
- [ ] 标注工具实现 (矩形框/多边形/关键点/分类)
- [ ] 标注继承功能
- [ ] 标注数据 API (创建/更新/删除/批量)
- [ ] 审核模块 (审核/退回/统计)

### 第三阶段: 数据与模型 (第 11-14 周)

- [ ] 数据导入 (支持文件夹/压缩包上传)
- [ ] 数据导出 (YOLO/COCO/VOC/JSON 格式)
- [ ] 模型推理服务搭建 (ONNX/PyTorch/LLM)
- [ ] 预标注功能 (批量推理 + 结果入库)
- [ ] 模型管理界面

### 第四阶段: 增强功能 (第 15-18 周)

- [ ] 统计分析仪表盘
- [ ] WebSocket 实时通知
- [ ] 操作日志审计
- [ ] 用户工作量统计与排行
- [ ] 标注质量分析报告
- [ ] 快捷键系统完善

### 第五阶段: 部署与优化 (第 19-22 周)

- [ ] Docker 容器化
- [ ] 生产环境部署配置
- [ ] Nginx 配置与 SSL
- [ ] 监控与告警 (Prometheus + Grafana)
- [ ] 性能优化 (数据库索引、缓存策略)
- [ ] 安全加固 (SQL 注入防护、XSS 防护、API 限流)
- [ ] 压力测试与调优
- [ ] 用户文档与操作手册

---

## 十四、非功能性需求

### 性能要求

- 图片加载: < 2s (单张 10MB 以内)
- 标注保存: < 500ms 响应
- 并发支持: 100 用户同时在线标注
- 预标注队列: 支持 1000 张图片批量处理

### 可用性要求

- 系统可用性: 99.5%+
- 数据备份: 每日自动备份
- 灾难恢复: RTO < 4h, RPO < 1h

### 安全要求

- 密码: bcrypt 加密存储
- 传输: HTTPS 强制加密
- 认证: JWT Token + Refresh Token 机制
- API 限流: 100 req/min/user
- 敏感操作: 二次确认 / 操作日志

### 可维护性

- 代码覆盖率: > 70%
- API 文档: OpenAPI 3.0 自动生成
- 部署: 一键部署脚本
