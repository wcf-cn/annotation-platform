## MODIFIED Requirements

### Requirement: User can register new account

用户可以注册新账号。注册流程 SHALL 创建待审批的注册申请，而非直接创建用户账号。

#### Scenario: Successful registration request
- **WHEN** 用户通过注册接口提交有效的用户名、邮箱和密码
- **THEN** 系统创建待审批的注册申请，返回申请ID，并提示用户等待审批

#### Scenario: First user becomes admin
- **WHEN** 系统中没有任何用户，第一个用户提交注册申请
- **THEN** 系统自动批准该申请，直接创建管理员账号

#### Scenario: Duplicate username
- **WHEN** 用户提交已被使用的用户名
- **THEN** 系统返回错误"用户名已被使用"

#### Scenario: Duplicate email
- **WHEN** 用户提交已被注册的邮箱
- **THEN** 系统返回错误"邮箱已被注册"

### Requirement: User can login with credentials

用户可以使用用户名和密码登录系统。系统 SHALL 验证用户身份并检查账号状态。

#### Scenario: Successful login
- **WHEN** 用户提交正确的用户名和密码，且账号状态为 active
- **THEN** 系统返回访问令牌和刷新令牌

#### Scenario: Invalid credentials
- **WHEN** 用户提交错误的用户名或密码
- **THEN** 系统返回401错误"用户名或密码错误"

#### Scenario: Inactive user
- **WHEN** 用户账号状态不是 active
- **THEN** 系统返回错误"账号未激活"
