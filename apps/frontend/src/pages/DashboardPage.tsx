import { useState, useEffect } from 'react'
import { Card, Row, Col, Statistic, Select, Tabs } from 'antd'
import {
  ProjectOutlined,
  PictureOutlined,
  CheckCircleOutlined,
  UserOutlined,
  FileTextOutlined,
} from '@ant-design/icons'
import { useQuery } from '@tanstack/react-query'
import { useAuthStore } from '../stores/auth'
import { UserStatsCard } from '../components/stats/UserStatsCard'
import { ProjectProgressChart } from '../components/stats/ProjectProgressChart'
import { QualityMetrics } from '../components/stats/QualityMetrics'
import { projectsApi } from '../api/projects'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:3000'

async function fetchStats(endpoint: string, token: string | null) {
  const headers: Record<string, string> = {}
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }
  const response = await fetch(`${API_URL}/api/stats${endpoint}`, { headers })
  if (!response.ok) throw new Error('Failed to fetch stats')
  return response.json()
}

export default function DashboardPage() {
  const { accessToken, user } = useAuthStore()
  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(null)

  // Fetch overview stats
  const { data: overviewStats, isLoading: overviewLoading } = useQuery({
    queryKey: ['stats', 'overview'],
    queryFn: () => fetchStats('/overview', accessToken),
  })

  // Fetch user stats
  const { data: userStats, isLoading: userLoading } = useQuery({
    queryKey: ['stats', 'user', user?.id],
    queryFn: () => fetchStats(`/users/${user?.id}`, accessToken),
    enabled: !!user?.id,
  })

  // Fetch projects for selector
  const { data: projects } = useQuery({
    queryKey: ['projects'],
    queryFn: () => projectsApi.list(0, 100),
  })

  // Fetch project stats when selected
  const { data: projectStats, isLoading: projectLoading } = useQuery({
    queryKey: ['stats', 'project', selectedProjectId],
    queryFn: () => fetchStats(`/projects/${selectedProjectId}`, accessToken),
    enabled: !!selectedProjectId,
  })

  // Fetch quality stats for selected project
  const { data: qualityStats, isLoading: qualityLoading } = useQuery({
    queryKey: ['stats', 'quality', selectedProjectId],
    queryFn: () => fetchStats(`/projects/${selectedProjectId}/quality`, accessToken),
    enabled: !!selectedProjectId && (user?.role === 'admin' || user?.role === 'manager'),
  })

  // Auto-select first project
  useEffect(() => {
    if (projects && projects.length > 0 && !selectedProjectId) {
      setSelectedProjectId(projects[0].id)
    }
  }, [projects, selectedProjectId])

  const handleExport = async (format: 'csv' | 'excel') => {
    const params = new URLSearchParams({ format })
    if (selectedProjectId) {
      params.append('project_id', selectedProjectId)
    }
    const url = `${API_URL}/api/stats/export?${params}`
    const headers: Record<string, string> = {}
    if (accessToken) {
      headers['Authorization'] = `Bearer ${accessToken}`
    }
    const response = await fetch(url, { headers })
    const blob = await response.blob()
    const downloadUrl = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = downloadUrl
    a.download = format === 'csv' ? 'stats_export.csv' : 'stats_export.xlsx'
    a.click()
    URL.revokeObjectURL(downloadUrl)
  }

  return (
    <div>
      <div style={{ marginBottom: 24, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h1 style={{ margin: 0 }}>Dashboard</h1>
        <div>
          <Select
            style={{ width: 250, marginRight: 16 }}
            placeholder="选择项目"
            value={selectedProjectId}
            onChange={setSelectedProjectId}
            options={projects?.map((p) => ({ value: p.id, label: p.name }))}
            allowClear
          />
          <Select
            style={{ width: 120 }}
            placeholder="导出"
            onChange={handleExport}
            options={[
              { value: 'csv', label: '导出 CSV' },
              { value: 'excel', label: '导出 Excel' },
            ]}
          />
        </div>
      </div>

      {/* Overview Statistics */}
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={4}>
          <Card loading={overviewLoading}>
            <Statistic
              title="项目总数"
              value={overviewStats?.projects_count || 0}
              prefix={<ProjectOutlined />}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card loading={overviewLoading}>
            <Statistic
              title="图片总数"
              value={overviewStats?.images_count || 0}
              prefix={<PictureOutlined />}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card loading={overviewLoading}>
            <Statistic
              title="任务总数"
              value={overviewStats?.tasks_count || 0}
              prefix={<FileTextOutlined />}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card loading={overviewLoading}>
            <Statistic
              title="已完成任务"
              value={overviewStats?.completed_tasks || 0}
              prefix={<CheckCircleOutlined />}
              valueStyle={{ color: '#3f8600' }}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card loading={overviewLoading}>
            <Statistic
              title="标注总数"
              value={overviewStats?.annotations_count || 0}
              prefix={<FileTextOutlined />}
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card loading={overviewLoading}>
            <Statistic
              title="活跃用户"
              value={overviewStats?.active_users || 0}
              prefix={<UserOutlined />}
            />
          </Card>
        </Col>
      </Row>

      {/* Main Content */}
      <Tabs
        defaultActiveKey="personal"
        items={[
          {
            key: 'personal',
            label: '我的统计',
            children: (
              <Row gutter={16}>
                <Col span={24}>
                  <UserStatsCard stats={userStats} loading={userLoading} />
                </Col>
              </Row>
            ),
          },
          {
            key: 'project',
            label: '项目进度',
            children: (
              <Row gutter={16}>
                <Col span={24}>
                  <ProjectProgressChart stats={projectStats} loading={projectLoading} />
                </Col>
              </Row>
            ),
          },
          ...(user?.role === 'admin' || user?.role === 'manager'
            ? [
                {
                  key: 'quality',
                  label: '质量分析',
                  children: (
                    <Row gutter={16}>
                      <Col span={24}>
                        <QualityMetrics stats={qualityStats} loading={qualityLoading} />
                      </Col>
                    </Row>
                  ),
                },
              ]
            : []),
        ]}
      />
    </div>
  )
}
