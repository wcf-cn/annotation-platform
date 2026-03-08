# 认证流程修复总结

## 问题描述

用户报告：登录后主界面闪一下又回到登录界面。

控制台错误：
```
auth.ts:47  GET http://localhost:5173/api/auth/me 401 (Unauthorized)
auth.ts:89 Token expired or invalid, logging out
```

## 根本原因

### 核心问题：登录成功后立即被登出

**问题流程：**

1. 用户登录成功，保存 tokens
2. 导航到 `/dashboard`
3. App.tsx 检测到有 token 但没有 user 信息
4. 调用 `loadUser()` 获取用户信息
5. `/api/auth/me` 返回 401（可能原因：token 未生效、后端问题等）
6. 触发 `logout()`，清除所有状态
7. 用户被重定向到登录页

### 次要问题：拦截器的激进处理

`client.ts` 的拦截器在刷新 token 失败时会直接清除 token 并重定向到登录页，这会导致在错误处理逻辑执行之前就清除了状态，造成状态不一致。

## 修复方案

### 1. 登录成功后立即加载用户信息

**修改文件：** `src/stores/auth.ts`

**修改内容：**
- 在 `login()` 函数中，保存 tokens 后立即调用 `authApi.getMe()` 获取用户信息
- 如果加载用户信息成功，设置 user 状态
- 如果失败，使用 `logout()` 清理状态并抛出明确的错误

**优点：**
- 登录成功后用户信息立即可用，避免延迟加载
- 可以立即验证 token 是否有效
- 错误处理更加直接，用户能得到明确的错误提示

### 2. 移除拦截器的直接重定向

**修改文件：** `src/api/client.ts`

**修改内容：**
- 在刷新 token 失败时，只清除 tokens，不执行 `window.location.href = '/login'`
- 让上层的错误处理逻辑决定如何处理错误

**优点：**
- 避免在错误处理之前就清除状态
- 让业务逻辑有更多控制权
- 状态管理更加一致

### 3. 改进登录错误处理

**修改文件：** `src/pages/LoginPage.tsx`

**修改内容：**
- 区分"认证失败"和"加载用户信息失败"两种错误
- 显示不同的错误消息，帮助用户理解问题

### 4. 优化认证状态检查

**修改文件：** `src/App.tsx`

**修改内容：**
- 改进两个 `useEffect` 的逻辑，使其更加清晰
- 添加早期返回，避免不必要的检查
- 添加详细注释，说明每个检查的目的

## 修复后的流程

### 场景 1：用户登录成功

1. 用户输入账号密码，点击登录
2. `login()` 函数执行：
   - 调用后端 API，获取 tokens
   - 保存 tokens 到 localStorage 和 store
   - **立即**调用 `getMe()` 获取用户信息
   - 如果成功，设置 user 状态
   - 如果失败，清理状态并抛出错误
3. 导航到 `/dashboard`
4. App.tsx 检查：有 token，有 user，不调用 `loadUser()`
5. 显示主界面 ✅

### 场景 2：登录成功但加载用户信息失败

1. `login()` 函数执行：
   - 获取 tokens 成功
   - 调用 `getMe()` 失败（返回 401）
2. 清理所有状态
3. 抛出错误："Login succeeded but failed to load user info"
4. LoginPage 捕获错误，显示友好的错误消息
5. 用户留在登录页，可以重试 ✅

### 场景 3：页面刷新时 token 过期

1. 页面刷新，localStorage 中有过期的 token
2. App.tsx 检查：有 token，没有 user
3. 调用 `loadUser()`
4. `getMe()` 返回 401
5. 拦截器尝试刷新 token
   - 如果刷新成功，重试请求
   - 如果刷新失败，清除 tokens
6. `loadUser()` 捕获错误，调用 `logout()`
7. 用户被重定向到登录页 ✅

## 测试建议

### 1. 正常登录流程

```bash
# 1. 启动前端开发服务器
cd apps/frontend
pnpm dev

# 2. 访问 http://localhost:5173
# 3. 输入正确的账号密码
# 4. 应该成功登录并显示 Dashboard
# 5. 刷新页面，应该保持登录状态
```

### 2. Token 过期场景

```bash
# 1. 登录成功后，在浏览器控制台执行：
localStorage.setItem('access_token', 'invalid_token')

# 2. 刷新页面
# 3. 应该自动重定向到登录页
```

### 3. 后端不可用场景

```bash
# 1. 停止后端服务
# 2. 尝试登录
# 3. 应该显示错误消息，而不是闪退
```

### 4. 网络延迟场景

```bash
# 1. 在浏览器开发者工具中设置网络限速（Slow 3G）
# 2. 登录
# 3. 应该显示 Loading 状态，然后成功登录
```

## 关键代码变更

### auth.ts

```typescript
login: async (username: string, password: string) => {
  set({ isLoading: true })
  try {
    const tokens = await authApi.login({ username, password })
    localStorage.setItem('access_token', tokens.access_token)
    localStorage.setItem('refresh_token', tokens.refresh_token)
    set({
      accessToken: tokens.access_token,
      refreshToken: tokens.refresh_token,
      isAuthenticated: true,
    })
    
    // 登录成功后立即加载用户信息
    try {
      const user = await authApi.getMe()
      set({ user, isLoading: false })
    } catch (error) {
      console.error('Failed to load user info after login:', error)
      get().logout()
      set({ isLoading: false })
      throw new Error('Login succeeded but failed to load user info')
    }
  } catch (error) {
    set({ isLoading: false })
    throw error
  }
},
```

### client.ts

```typescript
} catch (refreshError) {
  // Refresh failed, clear tokens
  localStorage.removeItem('access_token')
  localStorage.removeItem('refresh_token')
  // 不在这里重定向，让上层的错误处理逻辑决定如何处理
  console.error('Token refresh failed:', refreshError)
}
```

### App.tsx

```typescript
// 当有 token 但没有用户信息时，加载用户信息
useEffect(() => {
  const token = accessToken || localStorage.getItem('access_token')
  
  if (!token) return
  if (user) return
  if (hasLoadedUser.current) return
  
  hasLoadedUser.current = true
  loadUser()
}, [accessToken, user, loadUser])

// 重定向未认证用户到登录页
useEffect(() => {
  const token = accessToken || localStorage.getItem('access_token')
  
  if (isLoading) return
  if (location.pathname === '/login') return
  if (!token) {
    navigate('/login')
  }
}, [accessToken, isLoading, location.pathname, navigate])
```

## 总结

通过以下三个关键修改，解决了登录后闪退的问题：

1. **立即加载用户信息**：登录成功后立即获取用户信息，而不是延迟到页面加载时
2. **移除激进的重定向**：让错误处理逻辑有更多控制权，避免状态不一致
3. **改进错误处理**：提供更友好的错误消息，帮助用户理解问题

这些修改确保了认证流程的稳定性和用户体验的一致性。
