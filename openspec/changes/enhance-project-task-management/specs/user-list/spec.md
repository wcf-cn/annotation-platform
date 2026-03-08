## ADDED Requirements

### Requirement: Admin can list users

管理员/经理可以获取用户列表，用于任务指派时选择人员。

#### Scenario: List all users
- **WHEN** 管理员/经理请求用户列表
- **THEN** 系统返回所有活跃用户的列表，包含 id、username、email、role、status

#### Scenario: Filter by role
- **WHEN** 管理员/经理按角色筛选用户列表
- **THEN** 系统返回指定角色的用户列表

#### Scenario: Non-admin denied access
- **WHEN** 非管理员/经理用户请求用户列表
- **THEN** 系统返回 403 Forbidden 错误
