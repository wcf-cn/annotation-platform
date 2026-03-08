## ADDED Requirements

### Requirement: Public routes accessible without authentication

公开路由 SHALL 允许未认证用户访问，不应重定向到登录页。

#### Scenario: Access login page without authentication
- **WHEN** 未认证用户访问 `/login` 页面
- **THEN** 系统应正常显示登录页面，不进行重定向

#### Scenario: Access register page without authentication
- **WHEN** 未认证用户访问 `/register` 页面
- **THEN** 系统应正常显示注册页面，不进行重定向

#### Scenario: Access protected route without authentication
- **WHEN** 未认证用户访问需要认证的页面（如 `/dashboard`）
- **THEN** 系统应重定向到登录页
