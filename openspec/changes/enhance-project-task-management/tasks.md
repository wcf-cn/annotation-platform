## 1. 后端数据模型

- [x] 1.1 Image 模型添加 project_id 字段
- [x] 1.2 Project 模型添加 images 关系
- [x] 1.3 创建数据库迁移脚本
- [x] 1.4 创建默认项目并迁移现有图片数据

## 2. 后端 API - 图片管理

- [x] 2.1 修改图片上传 API，要求必填 project_id
- [x] 2.2 修改图片列表 API，支持 project_id 筛选参数
- [x] 2.3 更新图片相关的 Pydantic schemas

## 3. 后端 API - 用户列表

- [x] 3.1 创建用户列表 API 端点 GET /api/users
- [x] 3.2 添加角色筛选参数支持
- [x] 3.3 添加权限控制（仅 admin/manager 可访问）

## 4. 后端 API - 项目详情

- [x] 4.1 扩展项目详情 API 返回统计信息
- [x] 4.2 添加 task_count、image_count、annotation_count 字段
- [x] 4.3 更新 ProjectDetailResponse schema

## 5. 前端 API 层

- [x] 5.1 修改 imagesApi.upload 支持传递 project_id
- [x] 5.2 修改 imagesApi.list 支持项目筛选
- [x] 5.3 创建 usersApi.getList 方法
- [x] 5.4 更新前端类型定义

## 6. 前端 - 图片页面

- [x] 6.1 ImagesPage 添加项目筛选下拉框
- [x] 6.2 图片上传对话框添加项目选择（必填）

## 7. 前端 - 项目详情页

- [x] 7.1 创建 ProjectDetailPage 组件
- [x] 7.2 实现项目统计信息展示
- [x] 7.3 实现快捷操作按钮（创建任务、上传图片）
- [x] 7.4 实现任务/图片标签页切换
- [x] 7.5 在 App.tsx 添加路由
- [x] 7.6 修改项目列表支持点击跳转

## 8. 前端 - 任务创建完善

- [x] 8.1 任务创建表单添加标注员选择
- [x] 8.2 任务创建表单添加审核员选择
- [x] 8.3 任务创建表单添加图片关联（多选）
- [x] 8.4 任务创建表单添加截止日期选择
- [x] 8.5 实现图片选择时自动加载项目图片

## 9. 测试验证

- [x] 9.1 测试图片上传必须指定项目
- [x] 9.2 测试项目详情页面统计信息
- [x] 9.3 测试任务创建完整流程
- [x] 9.4 测试用户列表权限控制
