import { useEffect, useRef } from 'react'
import { Routes, Route, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { useAuthStore } from './stores/auth'
import MainLayout from './components/MainLayout'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import DashboardPage from './pages/DashboardPage'
import ProjectsPage from './pages/ProjectsPage'
import ProjectDetailPage from './pages/ProjectDetailPage'
import ImagesPage from './pages/ImagesPage'
import TasksPage from './pages/TasksPage'
import AnnotationWorkspace from './pages/AnnotationWorkspace'
import RegistrationRequestsPage from './pages/RegistrationRequestsPage'

function App() {
  const location = useLocation()
  const navigate = useNavigate()
  const { isAuthenticated, loadUser, isLoading, accessToken, user } = useAuthStore()
  const hasLoadedUser = useRef(false)

  // 当有 token 但没有用户信息时，加载用户信息
  useEffect(() => {
    const token = accessToken || localStorage.getItem('access_token')
    
    // 如果没有 token，直接返回
    if (!token) return
    
    // 如果已经有用户信息，不需要再加载
    if (user) return
    
    // 如果已经加载过，避免重复调用
    if (hasLoadedUser.current) return
    
    hasLoadedUser.current = true
    loadUser()
  }, [accessToken, user, loadUser])

  // 重定向未认证用户到登录页
  useEffect(() => {
    const token = accessToken || localStorage.getItem('access_token')
    
    // 如果正在加载，不要重定向
    if (isLoading) return
    
    // 如果在登录页或注册页，不需要重定向
    if (location.pathname === '/login' || location.pathname === '/register') return
    
    // 如果没有 token，跳转到登录页
    if (!token) {
      navigate('/login')
    }
  }, [accessToken, isLoading, location.pathname, navigate])

  if (isLoading) {
    return <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh' }}>
      Loading...
    </div>
  }

  // 使用 token 是否存在来判断是否认证
  const hasToken = accessToken || localStorage.getItem('access_token')

  return (
    <div className="app">
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route
          path="/*"
          element={
            hasToken ? (
              <MainLayout>
                <Routes>
                  <Route path="/dashboard" element={<DashboardPage />} />
                  <Route path="/projects" element={<ProjectsPage />} />
                  <Route path="/projects/:id" element={<ProjectDetailPage />} />
                  <Route path="/images" element={<ImagesPage />} />
                  <Route path="/tasks" element={<TasksPage />} />
                  <Route path="/annotate/:taskId" element={<AnnotationWorkspace />} />
                  <Route path="/admin/registration-requests" element={<RegistrationRequestsPage />} />
                  <Route path="/" element={<Navigate to="/dashboard" replace />} />
                </Routes>
              </MainLayout>
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />
      </Routes>
    </div>
  )
}

export default App
