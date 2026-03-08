## Why

Images 页面的图片缩略图无法显示。后端 `/api/images/{id}/file` 接口需要认证，但前端获取图片时使用的是 `<img>` 标签直接请求 URL，无法携带 Authorization header，导致 401 错误，图片无法加载。

## What Changes

- 修改图片文件获取接口，支持通过 URL query 参数传递 token 进行认证
- 或者修改前端使用 fetch 获取图片并转为 blob URL 显示

## Capabilities

### New Capabilities

无新增功能。

### Modified Capabilities

无需求变更，仅为 bug 修复。

## Impact

- **后端**: `apps/backend/app/api/images.py` - 修改文件获取接口支持 token 参数认证
- **前端**: `apps/frontend/src/api/images.ts` - 修改 getFileUrl 方法携带 token
