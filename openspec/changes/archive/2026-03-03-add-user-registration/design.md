## Context

当前系统使用 FastAPI (后端) + React + TypeScript (前端) 架构，用户认证基于 JWT Token。现有用户模型包含 `status` 字段用于控制用户状态（active/inactive），但缺少注册审批流程。新用户只能通过管理员在后台手动创建账号。

## Goals / Non-Goals

**Goals:**
- 实现用户注册申请流程，用户可自行提交注册申请
- 实现管理员审批流程，审批通过后账号激活
- 实现审批拒绝功能，管理员可拒绝申请
- 用户可查看自己申请的审批状态
- 保持系统安全性，未经审批的账号无法登录

**Non-Goals:**
- 不实现邮件验证功能
- 不实现批量审批功能
- 不实现邀请码注册功能

## Decisions

### 1. 数据模型设计

**决定**: 创建独立的 `RegistrationRequest` 表，而不是复用 `User` 表

**理由**:
- 关注点分离：注册申请和用户是不同的业务实体
- 审批流程可能有额外信息（如申请理由、审批意见）
- 避免污染用户表，保持用户表简洁

**数据结构**:
```
RegistrationRequest:
  - id: UUID
  - username: str (unique)
  - email: str (unique)
  - password_hash: str
  - status: enum (pending/approved/rejected)
  - reason: str (optional, 申请理由)
  - admin_note: str (optional, 审批备注)
  - created_at: datetime
  - updated_at: datetime
  - reviewed_by: UUID (optional, 审批管理员ID)
  - reviewed_at: datetime (optional)
```

### 2. 审批流程

**决定**: 审批通过后自动创建用户账号

**流程**:
1. 用户提交注册申请 → 创建 RegistrationRequest (status: pending)
2. 管理员审批通过 → 创建 User (status: active)，更新 RegistrationRequest (status: approved)
3. 管理员拒绝 → 更新 RegistrationRequest (status: rejected)

**理由**: 简化实现，避免用户表出现大量待审批用户

### 3. API 设计

**新增端点**:
- `POST /api/auth/register-request` - 提交注册申请
- `GET /api/auth/register-request/status` - 查看申请状态（需登录或使用申请ID）
- `GET /api/admin/registration-requests` - 列出待审批申请（管理员）
- `POST /api/admin/registration-requests/{id}/approve` - 批准申请（管理员）
- `POST /api/admin/registration-requests/{id}/reject` - 拒绝申请（管理员）

### 4. 前端实现

**新增页面**:
- 注册页面 (`/register`) - 包含注册表单
- 管理员审批页面 (`/admin/registration-requests`) - 待审批列表

**修改页面**:
- 登录页面 - 添加"注册账号"链接

## Risks / Trade-offs

- **风险**: 恶意批量注册申请 → **缓解**: 可后续添加验证码或限流机制
- **风险**: 用户忘记申请状态 → **缓解**: 申请成功后显示申请ID，建议用户保存
- **权衡**: 不实现邮件通知 → 用户需主动查询状态，但减少系统复杂度
