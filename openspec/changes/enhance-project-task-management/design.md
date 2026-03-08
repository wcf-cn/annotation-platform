## Context

当前系统使用 FastAPI + PostgreSQL 后端，React + TypeScript + Ant Design 前端。Image 模型目前没有 `project_id` 字段，图片与项目之间没有直接关联。任务创建表单缺少人员指派和图片关联功能。

## Goals / Non-Goals

**Goals:**
- 图片与项目建立直接关联
- 提供项目详情页面展示统计信息
- 完善任务创建功能，支持人员指派和图片关联
- 提供用户列表 API 供任务指派使用

**Non-Goals:**
- 不修改现有标注工作流
- 不实现批量任务创建
- 不实现任务模板功能

## Decisions

### 1. Image 模型修改

**决定**: 在 Image 表添加 `project_id` 外键，设为必填字段

**数据结构变更**:
```python
class Image(Base):
    # 新增字段
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE")
    )
    # 新增关系
    project: Mapped["Project"] = relationship("Project", back_populates="images")
```

**迁移策略**: 现有图片数据需要处理
- 方案 A: 创建默认项目迁移现有图片
- 方案 B: 允许 project_id 为空，新上传必填

**决定**: 采用方案 A，创建一个"未分类"项目迁移现有图片

### 2. 项目详情页面设计

**页面布局**:
```
┌─────────────────────────────────────────────────────────────┐
│  项目名称                                    [编辑] [删除]   │
│  描述信息...                                                │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │ 任务数   │ │ 图片数   │ │ 已标注   │ │ 待审核   │       │
│  │   12     │ │   156    │ │   89     │ │   23     │       │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
├─────────────────────────────────────────────────────────────┤
│  快捷操作: [创建任务] [上传图片] [管理标签]                  │
├─────────────────────────────────────────────────────────────┤
│  Tab: [任务列表] [图片列表] [标签配置]                       │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                                                     │   │
│  │              任务/图片/标签内容                      │   │
│  │                                                     │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

**API 设计**: 扩展项目详情 API 返回统计信息
```python
class ProjectDetailResponse(ProjectResponse):
    task_count: int
    image_count: int
    annotation_count: int
    pending_review_count: int
```

### 3. 用户列表 API

**端点**: `GET /api/users`

**权限**: 仅 admin/manager 可访问

**响应**:
```python
class UserListResponse(BaseModel):
    id: uuid.UUID
    username: str
    email: str
    role: str
    status: str
```

**筛选**: 支持按角色筛选（annotator, reviewer, manager）

### 4. 任务创建表单增强

**新增字段**:
| 字段 | 组件 | 数据来源 |
|------|------|----------|
| assignee_id | Select | 用户列表 API |
| reviewer_id | Select | 用户列表 API |
| image_ids | Transfer/Select | 项目图片列表 |
| due_date | DatePicker | - |

**表单流程**:
1. 选择项目
2. 加载该项目的可选图片
3. 加载可选的用户列表
4. 填写任务信息并提交

## Risks / Trade-offs

- **风险**: 现有图片数据迁移 → **缓解**: 创建"未分类"项目，迁移时自动关联
- **风险**: 任务创建表单变复杂 → **缓解**: 分步骤引导，字段分组展示
- **权衡**: 用户列表 API 权限限制 → 仅管理员/经理可访问，防止信息泄露

## Migration Plan

1. 创建数据库迁移脚本
2. 创建默认项目"未分类"
3. 将现有图片关联到"未分类"项目
4. 部署后端 API 更新
5. 部署前端更新
