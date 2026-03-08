## ADDED Requirements

### Requirement: User can view project detail page

用户可以访问项目详情页面，查看项目信息和统计数据。

#### Scenario: View project detail
- **WHEN** 用户点击项目列表中的某个项目
- **THEN** 系统导航到项目详情页面 `/projects/:id`，显示项目信息和统计数据

#### Scenario: Project not found
- **WHEN** 用户访问不存在的项目 ID
- **THEN** 系统显示 404 错误页面

### Requirement: Project detail shows statistics

项目详情页面 SHALL 显示项目统计信息，包括任务数、图片数、标注进度等。

#### Scenario: Display task count
- **WHEN** 项目详情页面加载
- **THEN** 系统显示该项目下的任务总数

#### Scenario: Display image count
- **WHEN** 项目详情页面加载
- **THEN** 系统显示该项目下的图片总数

#### Scenario: Display annotation progress
- **WHEN** 项目详情页面加载
- **THEN** 系统显示已标注图片数和待审核数

### Requirement: Project detail provides quick actions

项目详情页面 SHALL 提供快捷操作入口。

#### Scenario: Quick create task
- **WHEN** 用户点击"创建任务"按钮
- **THEN** 系统打开任务创建对话框，自动选择当前项目

#### Scenario: Quick upload image
- **WHEN** 用户点击"上传图片"按钮
- **THEN** 系统打开图片上传对话框，自动关联当前项目
