import { Card, Statistic, Row, Col, Progress, Table, Tag } from 'antd'
import { UserOutlined, CheckCircleOutlined } from '@ant-design/icons'

interface UserStats {
  user_id: string
  total_annotations: number
  period_annotations: number
  reviewed_annotations: number
  approved_annotations: number
  rejected_annotations: number
  approval_rate: number
  assigned_tasks: number
  completed_tasks: number
  daily_trend: Array<{ date: string; count: number }>
}

interface Props {
  stats?: UserStats
  loading?: boolean
}

export function UserStatsCard({ stats, loading }: Props) {
  if (!stats) return null

  const columns = [
    {
      title: '日期',
      dataIndex: 'date',
      key: 'date',
    },
    {
      title: '标注数',
      dataIndex: 'count',
      key: 'count',
      render: (count: number) => <Tag color="blue">{count}</Tag>,
    },
  ]

  return (
    <Card title="我的工作量统计" loading={loading}>
      <Row gutter={16}>
        <Col span={6}>
          <Statistic
            title="总标注数"
            value={stats.total_annotations}
            prefix={<UserOutlined />}
          />
        </Col>
        <Col span={6}>
          <Statistic
            title="本期标注"
            value={stats.period_annotations}
            valueStyle={{ color: '#1890ff' }}
          />
        </Col>
        <Col span={6}>
          <Statistic
            title="已审核"
            value={stats.reviewed_annotations}
            prefix={<CheckCircleOutlined />}
            valueStyle={{ color: '#52c41a' }}
          />
        </Col>
        <Col span={6}>
          <Statistic
            title="通过率"
            value={stats.approval_rate}
            suffix="%"
            valueStyle={{ color: stats.approval_rate >= 80 ? '#52c41a' : '#faad14' }}
          />
        </Col>
      </Row>

      <div style={{ marginTop: 24 }}>
        <h4>审核情况</h4>
        <Row gutter={16}>
          <Col span={12}>
            <Progress
              percent={stats.approval_rate}
              status="success"
              format={() => `通过: ${stats.approved_annotations}`}
            />
          </Col>
          <Col span={12}>
            <Progress
              percent={100 - stats.approval_rate}
              status="exception"
              format={() => `拒绝: ${stats.rejected_annotations}`}
            />
          </Col>
        </Row>
      </div>

      <div style={{ marginTop: 24 }}>
        <h4>任务完成情况</h4>
        <Progress
          percent={Math.round((stats.completed_tasks / Math.max(stats.assigned_tasks, 1)) * 100)}
          format={() => `${stats.completed_tasks} / ${stats.assigned_tasks}`}
        />
      </div>

      <div style={{ marginTop: 24 }}>
        <h4>近期标注趋势</h4>
        <Table
          dataSource={stats.daily_trend?.slice(-7)}
          columns={columns}
          rowKey="date"
          pagination={false}
          size="small"
        />
      </div>
    </Card>
  )
}
