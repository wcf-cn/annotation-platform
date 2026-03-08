## MODIFIED Requirements

### Requirement: Task creation supports assignment

任务创建 SHALL 支持指派标注员和审核员。

#### Scenario: Assign annotator
- **WHEN** 管理员/经理创建任务时选择标注员
- **THEN** 系统将任务指派给该标注员

#### Scenario: Assign reviewer
- **WHEN** 管理员/经理创建任务时选择审核员
- **THEN** 系统将审核任务指派给该审核员

#### Scenario: No assignment required
- **WHEN** 管理员/经理创建任务时不选择标注员或审核员
- **THEN** 系统创建未指派的任务

### Requirement: Task creation supports image association

任务创建 SHALL 支持关联项目图片。

#### Scenario: Associate images
- **WHEN** 管理员/经理创建任务时选择多张图片
- **THEN** 系统创建任务并关联所选图片

#### Scenario: Images from different project
- **WHEN** 管理员/经理尝试关联不同项目的图片
- **THEN** 系统返回错误"图片必须属于同一项目"

### Requirement: Task creation supports due date

任务创建 SHALL 支持设置截止日期。

#### Scenario: Set due date
- **WHEN** 管理员/经理创建任务时设置截止日期
- **THEN** 系统保存任务的截止日期

#### Scenario: Overdue task indicator
- **WHEN** 任务超过截止日期未完成
- **THEN** 系统在任务列表中显示超期标记
