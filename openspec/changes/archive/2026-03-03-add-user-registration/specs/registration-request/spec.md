## ADDED Requirements

### Requirement: User can submit registration request

用户可以提交注册申请，包含用户名、邮箱、密码等信息。系统 SHALL 验证输入的有效性并创建待审批的注册申请。

#### Scenario: Successful registration request submission
- **WHEN** 用户提交有效的注册申请（用户名、邮箱、密码均有效且未被占用）
- **THEN** 系统创建待审批状态的注册申请，并返回申请ID

#### Scenario: Duplicate username
- **WHEN** 用户提交的注册申请用户名已存在（在用户表或注册申请表中）
- **THEN** 系统拒绝申请并返回"用户名已被使用"错误

#### Scenario: Duplicate email
- **WHEN** 用户提交的注册申请邮箱已存在（在用户表或注册申请表中）
- **THEN** 系统拒绝申请并返回"邮箱已被注册"错误

### Requirement: User can view registration request status

用户可以查看自己注册申请的审批状态。

#### Scenario: View pending request
- **WHEN** 用户查询申请ID对应的状态，申请处于待审批状态
- **THEN** 系统返回"待审批"状态和申请时间

#### Scenario: View approved request
- **WHEN** 用户查询申请ID对应的状态，申请已被批准
- **THEN** 系统返回"已批准"状态，并提示用户可以登录

#### Scenario: View rejected request
- **WHEN** 用户查询申请ID对应的状态，申请已被拒绝
- **THEN** 系统返回"已拒绝"状态和拒绝原因（如有）

### Requirement: Admin can list pending registration requests

管理员可以查看所有待审批的注册申请列表。

#### Scenario: List pending requests
- **WHEN** 管理员请求待审批申请列表
- **THEN** 系统返回所有待审批状态的注册申请，包含用户名、邮箱、申请时间等信息

### Requirement: Admin can approve registration request

管理员可以批准注册申请，批准后自动创建用户账号。

#### Scenario: Approve pending request
- **WHEN** 管理员批准一个待审批的注册申请
- **THEN** 系统创建对应的用户账号（状态为active），更新申请状态为已批准

#### Scenario: Approve already processed request
- **WHEN** 管理员尝试批准一个已处理的申请
- **THEN** 系统返回错误"该申请已被处理"

### Requirement: Admin can reject registration request

管理员可以拒绝注册申请，并可选添加拒绝原因。

#### Scenario: Reject pending request
- **WHEN** 管理员拒绝一个待审批的注册申请，并提供拒绝原因
- **THEN** 系统更新申请状态为已拒绝，记录拒绝原因和审批人

#### Scenario: Reject already processed request
- **WHEN** 管理员尝试拒绝一个已处理的申请
- **THEN** 系统返回错误"该申请已被处理"

### Requirement: Only admin can manage registration requests

只有管理员角色可以审批注册申请。

#### Scenario: Non-admin tries to approve
- **WHEN** 非管理员用户尝试访问审批接口
- **THEN** 系统返回403 Forbidden错误

#### Scenario: Non-admin tries to list requests
- **WHEN** 非管理员用户尝试获取待审批列表
- **THEN** 系统返回403 Forbidden错误
