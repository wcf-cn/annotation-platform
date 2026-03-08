## MODIFIED Requirements

### Requirement: Image must belong to a project

图片上传时 SHALL 指定所属项目 ID，图片必须属于一个项目。

#### Scenario: Upload image with project
- **WHEN** 用户上传图片并指定项目 ID
- **THEN** 系统创建图片记录并关联到指定项目

#### Scenario: Upload image without project
- **WHEN** 用户上传图片但未指定项目 ID
- **THEN** 系统返回错误"项目 ID 必填"

#### Scenario: Upload to non-existent project
- **WHEN** 用户上传图片到不存在的项目
- **THEN** 系统返回错误"项目不存在"

### Requirement: Image list can filter by project

图片列表 SHALL 支持按项目 ID 筛选。

#### Scenario: List images by project
- **WHEN** 用户请求指定项目的图片列表
- **THEN** 系统返回该项目下的所有图片

#### Scenario: List all images without filter
- **WHEN** 用户请求图片列表不指定项目
- **THEN** 系统返回所有图片（保持向后兼容）
