## Why

注册页面在加载时会闪退到登录界面。这是因为 App.tsx 中的重定向逻辑只排除了 `/login` 页面，没有排除 `/register` 页面。当未认证用户访问注册页面时，会被自动重定向到登录页。

## What Changes

- 修改 App.tsx 中的重定向逻辑，将 `/register` 页面加入不需要认证的白名单

## Capabilities

### New Capabilities

无新增功能。

### Modified Capabilities

无需求变更，仅为 bug 修复。

## Impact

- **前端**: `apps/frontend/src/App.tsx` - 修改重定向逻辑
