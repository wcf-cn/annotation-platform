## ADDED Requirements

### Requirement: Images display with authenticated requests

图片 SHALL 通过带认证的请求获取并显示。前端 SHALL 使用 fetch API 携带认证 token 获取图片，然后使用 blob URL 显示。

#### Scenario: Display image thumbnail
- **WHEN** 用户访问 Images 页面
- **THEN** 系统通过认证请求获取图片并显示缩略图

#### Scenario: Image load failure
- **WHEN** 图片加载失败（如 token 过期或图片不存在）
- **THEN** 系统显示加载失败占位符

#### Scenario: Memory cleanup on unmount
- **WHEN** 用户离开 Images 页面
- **THEN** 系统释放所有 blob URLs 避免内存泄漏
