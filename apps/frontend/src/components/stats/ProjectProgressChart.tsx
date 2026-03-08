import { Card, Progress, Table, Tag, Row, Col } from 'antd'

interface TaskProgress {
  task_id: string
  task_name: string
  status: string
  total_images: number
}

interface ProjectStats {
  project_id: string
  project_name: string
  project_status: string
  total_tasks: number
  pending_tasks: number
  in_progress_tasks: number
  completed_tasks: number
  images_count: number
  annotations_count: number
  completion_rate: number
  task_progress: TaskProgress[]
}

interface Props {
  stats?: ProjectStats
  loading?: boolean
}

const statusColors: Record<string, string> = {
  pending: 'default',
  in_progress: 'processing',
  completed: 'success',
}

const statusLabels: Record<string, string> = {
  pending: '待处理',
  in_progress: '进行中',
  completed: '已完成',
}

export function ProjectProgressChart({ stats, loading }: Props) {
  if (!stats) return null

  const columns = [
    {
      title: '任务名称',
      dataIndex: 'task_name',
      key: 'task_name',
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag color={statusColors[status]}>{statusLabels[status] || status}</Tag>
      ),
    },
    {
      title: '图片数',
      dataIndex: 'total_images',
      key: 'total_images',
    },
  ]

  return (
    <Card title={`项目进度: ${stats.project_name}`} loading={loading}>
      <div style={{ marginBottom: 16 }}>
        <Progress
          type="circle"
          percent={stats.completion_rate}
          format={(percent) => `${percent}% 完成`}
        />
      </div>

      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={6}>
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: 24, fontWeight: 'bold' }}>{stats.total_tasks}</div>
            <div style={{ color: '#666' }}>总任务</div>
          </div>
        </Col>
        <Col span={6}>
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: 24, fontWeight: 'bold', color: '#faad14' }}>
              {stats.pending_tasks}
            </div>
            <div style={{ color: '#666' }}>待处理</div>
          </div>
        </Col>
        <Col span={6}>
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: 24, fontWeight: 'bold', color: '#1890ff' }}>
              {stats.in_progress_tasks}
            </div>
            <div style={{ color: '#666' }}>进行中</div>
          </div>
        </Col>
        <Col span={6}>
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: 24, fontWeight: 'bold', color: '#52c41a' }}>
              {stats.completed_tasks}
            </div>
            <div style={{ color: '#666' }}>已完成</div>
          </div>
        </Col>
      </Row>

      <div style={{ marginBottom: 16 }}>
        <h4>统计</h4>
        <Row gutter={16}>
          <Col span={12}>
            <div>图片总数: {stats.images_count}</div>
          </Col>
          <Col span={12}>
            <div>标注总数: {stats.annotations_count}</div>
          </Col>
        </Row>
      </div>

      <div>
        <h4>任务列表</h4>
        <Table
          dataSource={stats.task_progress}
          columns={columns}
          rowKey="task_id"
          pagination={{ pageSize: 5 }}
          size="small"
        />
      </div>
    </Card>
  )
}
