import { Card, Row, Col, Statistic } from 'antd'
import { ProjectOutlined, PictureOutlined, CheckCircleOutlined, UserOutlined } from '@ant-design/icons'
import { useQuery } from '@tanstack/react-query'
import { projectsApi } from '../api/projects'
import { imagesApi } from '../api/images'
import { tasksApi } from '../api/tasks'

export default function DashboardPage() {
  const { data: projects } = useQuery({
    queryKey: ['projects'],
    queryFn: () => projectsApi.list(0, 100),
  })

  const { data: images } = useQuery({
    queryKey: ['images'],
    queryFn: () => imagesApi.list(0, 100),
  })

  const { data: tasks } = useQuery({
    queryKey: ['tasks'],
    queryFn: () => tasksApi.list(),
  })

  const completedTasks = tasks?.filter((t) => t.status === 'completed').length || 0

  return (
    <div>
      <h1 style={{ marginBottom: 24 }}>Dashboard</h1>

      <Row gutter={16}>
        <Col span={6}>
          <Card>
            <Statistic
              title="Projects"
              value={projects?.length || 0}
              prefix={<ProjectOutlined />}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="Images"
              value={images?.length || 0}
              prefix={<PictureOutlined />}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="Tasks"
              value={tasks?.length || 0}
              prefix={<UserOutlined />}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="Completed"
              value={completedTasks}
              prefix={<CheckCircleOutlined />}
              valueStyle={{ color: '#3f8600' }}
            />
          </Card>
        </Col>
      </Row>

      <Card title="Recent Projects" style={{ marginTop: 24 }}>
        {projects && projects.length > 0 ? (
          <ul>
            {projects.slice(0, 5).map((project) => (
              <li key={project.id}>
                <strong>{project.name}</strong> - {project.status}
              </li>
            ))}
          </ul>
        ) : (
          <p>No projects yet. Create your first project to get started!</p>
        )}
      </Card>
    </div>
  )
}
