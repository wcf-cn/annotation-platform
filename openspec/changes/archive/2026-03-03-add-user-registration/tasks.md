## 1. 后端数据模型

- [x] 1.1 创建 RegistrationRequest 模型（包含 id, username, email, password_hash, status, reason, admin_note, created_at, updated_at, reviewed_by, reviewed_at 字段）
- [x] 1.2 创建数据库迁移脚本
- [x] 1.3 创建 RegistrationRequest 的 Pydantic schemas（RegistrationRequestCreate, RegistrationRequestResponse, RegistrationRequestList, ApprovalRequest, RejectionRequest）

## 2. 后端 API - 注册申请

- [x] 2.1 实现 POST /api/auth/register-request 端点（提交注册申请）
- [x] 2.2 实现 GET /api/auth/register-request/status 端点（查询申请状态）
- [x] 2.3 修改现有 POST /api/auth/register 端点，改为创建注册申请
- [x] 2.4 添加第一个用户自动成为管理员的逻辑

## 3. 后端 API - 管理员审批

- [x] 3.1 创建管理员权限依赖函数（require_admin）
- [x] 3.2 实现 GET /api/admin/registration-requests 端点（列出待审批申请）
- [x] 3.3 实现 POST /api/admin/registration-requests/{id}/approve 端点（批准申请）
- [x] 3.4 实现 POST /api/admin/registration-requests/{id}/reject 端点（拒绝申请）

## 4. 后端测试

- [x] 4.1 编写 RegistrationRequest 模型测试
- [x] 4.2 编写注册申请 API 测试
- [x] 4.3 编写管理员审批 API 测试

## 5. 前端 - 注册页面

- [x] 5.1 创建 RegisterPage 组件（注册表单）
- [x] 5.2 添加注册 API 调用函数
- [x] 5.3 实现注册成功后的提示和跳转
- [x] 5.4 在 App.tsx 添加注册页面路由

## 6. 前端 - 登录页面修改

- [x] 6.1 在登录页面添加"注册账号"链接

## 7. 前端 - 管理员审批页面

- [x] 7.1 创建 RegistrationRequestsPage 组件（待审批列表）
- [x] 7.2 实现审批和拒绝操作
- [x] 7.3 添加管理员审批 API 调用函数
- [x] 7.4 在 App.tsx 添加审批页面路由
- [x] 7.5 在导航菜单添加审批入口（仅管理员可见）

## 8. 集成测试

- [x] 8.1 测试完整注册审批流程
- [x] 8.2 测试第一个用户自动成为管理员
- [x] 8.3 测试权限控制
