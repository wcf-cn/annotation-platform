## Context

App.tsx 中有一个 useEffect 负责将未认证用户重定向到登录页。当前逻辑只排除了 `/login` 路径，导致 `/register` 页面也会触发重定向。

## Goals / Non-Goals

**Goals:**
- 修复注册页面的重定向问题
- 保持登录页面的现有行为

**Non-Goals:**
- 不修改其他路由逻辑
- 不添加新的公开页面

## Decisions

### 1. 修复方案

**决定**: 在重定向检查中添加 `/register` 路径排除

**代码位置**: `apps/frontend/src/App.tsx` 第 44-45 行

**修改前**:
```javascript
if (location.pathname === '/login') return
```

**修改后**:
```javascript
if (location.pathname === '/login' || location.pathname === '/register') return
```

**理由**: 这是最简单直接的修复，只需添加一个条件判断，不需要引入新的架构模式。

### 2. 可选方案：公开路由配置

考虑到未来可能有更多公开页面（如忘记密码、帮助文档等），可以考虑抽取公开路由配置：

```javascript
const PUBLIC_ROUTES = ['/login', '/register']

// 在 useEffect 中
if (PUBLIC_ROUTES.includes(location.pathname)) return
```

**决定**: 暂不采用，保持简单。如果未来有更多公开页面再重构。

## Risks / Trade-offs

- **风险**: 无明显风险，这是一个简单的 bug 修复
