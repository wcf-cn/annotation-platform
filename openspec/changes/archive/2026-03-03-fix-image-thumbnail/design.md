## Context

Images 页面使用 `<img>` 标签显示缩略图，src 指向 `/api/images/{id}/file`。由于 `<img>` 标签无法携带自定义 header，而后端接口要求 Bearer token 认证，导致请求返回 401 错误。

## Goals / Non-Goals

**Goals:**
- 图片缩略图能正常显示
- 保持接口安全性，不暴露无认证的图片访问

**Non-Goals:**
- 不实现公开图片访问功能
- 不修改整体认证架构

## Decisions

### 1. 解决方案选择

**方案 A: URL token 参数认证**
- 在 URL 中添加 `?token=xxx` 参数
- 后端同时支持 header 和 query 参数两种认证方式
- 优点：简单直接，前端改动小
- 缺点：token 会出现在 URL 和服务器日志中

**方案 B: 前端 fetch + Blob URL**
- 前端使用 fetch 获取图片，携带 Authorization header
- 将响应转为 blob URL 显示
- 优点：token 不会出现在 URL 中
- 缺点：需要额外的网络请求处理，实现稍复杂

**决定**: 采用方案 B（前端 fetch + Blob URL）

**理由**:
1. 更安全，token 不会泄露到 URL
2. 符合安全最佳实践
3. 实现复杂度可接受

### 2. 实现细节

**前端改动**:
```typescript
// images.ts
getFileUrl: async (id: string): Promise<string> => {
  const token = localStorage.getItem('access_token')
  const response = await fetch(`/api/images/${id}/file`, {
    headers: { Authorization: `Bearer ${token}` }
  })
  const blob = await response.blob()
  return URL.createObjectURL(blob)
}
```

**ImagesPage 改动**:
- 使用 state 存储图片 blob URLs
- 在组件加载时预加载所有图片
- 组件卸载时释放 blob URLs

## Risks / Trade-offs

- **风险**: Blob URL 内存泄漏 → **缓解**: 在 useEffect 清理函数中调用 `URL.revokeObjectURL()`
- **权衡**: 增加了一次额外的渲染周期用于加载图片 URL
