import { useEffect } from 'react'
import { Routes, Route, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { useAuthStore } from './stores/auth'
import MainLayout from './components/MainLayout'
import LoginPage from './pages/LoginPage'
import DashboardPage from './pages/DashboardPage'
import ProjectsPage from './pages/ProjectsPage'
import ImagesPage from './pages/ImagesPage'
import TasksPage from './pages/TasksPage'
import AnnotationWorkspace from './pages/AnnotationWorkspace'

function App() {
  const location = useLocation()
  const navigate = useNavigate()
  const { isAuthenticated, loadUser, isLoading } = useAuthStore()

  useEffect(() => {
    loadUser()
  }, [loadUser])

  useEffect(() => {
    if (!isAuthenticated && !isLoading && location.pathname !== '/login') {
      navigate('/login')
    }
  }, [isAuthenticated, isLoading, location.pathname, navigate])

  if (isLoading) {
    return <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh' }}>
      Loading...
    </div>
  }

  return (
    <div className="app">
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/*"
          element={
            isAuthenticated ? (
              <MainLayout>
                <Routes>
                  <Route path="/dashboard" element={<DashboardPage />} />
                  <Route path="/projects" element={<ProjectsPage />} />
                  <Route path="/images" element={<ImagesPage />} />
                  <Route path="/tasks" element={<TasksPage />} />
                  <Route path="/annotate/:taskId" element={<AnnotationWorkspace />} />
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
