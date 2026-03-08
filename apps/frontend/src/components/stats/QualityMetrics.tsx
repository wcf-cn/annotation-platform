import { Card, Table, Progress, Tag } from 'antd'
import { Pie } from '@ant-design/charts'

interface QualityStats {
  project_id: string
  total_reviewed: number
  approved: number
  rejected: number
  approval_rate: number
  rejection_rate: number
  label_distribution: Array<{ label: string; count: number }>
  annotator_performance: Array<{
    user_id: string
    username: string
    total_annotations: number
    approved: number
    rejected: number
    approval_rate: number
  }>
}

interface Props {
  stats?: QualityStats
  loading?: boolean
}

export function QualityMetrics({ stats, loading }: Props) {
  if (!stats) return null

  const annotatorColumns = [
    {
      title: '标注员',
      dataIndex: 'username',
      key: 'username',
    },
    {
      title: '标注数',
      dataIndex: 'total_annotations',
      key: 'total_annotations',
      sorter: (a: { total_annotations: number }, b: { total_annotations: number }) =>
        a.total_annotations - b.total_annotations,
    },
    {
      title: '通过数',
      dataIndex: 'approved',
      key: 'approved',
      render: (v: number) => <Tag color="green">{v}</Tag>,
    },
    {
      title: '拒绝数',
      dataIndex: 'rejected',
      key: 'rejected',
      render: (v: number) => <Tag color="red">{v}</Tag>,
    },
    {
      title: '通过率',
      dataIndex: 'approval_rate',
      key: 'approval_rate',
      render: (rate: number) => (
        <Progress
          percent={rate}
          size="small"
          status={rate >= 80 ? 'success' : rate >= 60 ? 'normal' : 'exception'}
        />
      ),
      sorter: (a: { approval_rate: number }, b: { approval_rate: number }) =>
        a.approval_rate - b.approval_rate,
    },
  ]

  const pieConfig = {
    data: stats.label_distribution,
    angleField: 'count',
    colorField: 'label',
    radius: 0.8,
    label: {
      type: 'outer',
      content: '{name} {percentage}',
    },
    legend: {
      position: 'bottom' as const,
    },
  }

  return (
    <Card title="标注质量分析" loading={loading}>
      <div style={{ marginBottom: 24 }}>
        <h4>审核概览</h4>
        <div style={{ display: 'flex', gap: 32, alignItems: 'center' }}>
          <Progress
            type="circle"
            percent={stats.approval_rate}
            strokeColor="#52c41a"
            format={(percent) => (
              <span>
                <div>通过率</div>
                <div style={{ fontSize: 24 }}>{percent}%</div>
              </span>
            )}
          />
          <div>
            <div>已审核: {stats.total_reviewed}</div>
            <div style={{ color: '#52c41a' }}>通过: {stats.approved}</div>
            <div style={{ color: '#ff4d4f' }}>拒绝: {stats.rejected}</div>
          </div>
        </div>
      </div>

      {stats.label_distribution && stats.label_distribution.length > 0 && (
        <div style={{ marginBottom: 24 }}>
          <h4>标注分布</h4>
          <Pie {...pieConfig} />
        </div>
      )}

      {stats.annotator_performance && stats.annotator_performance.length > 0 && (
        <div>
          <h4>标注员表现</h4>
          <Table
            dataSource={stats.annotator_performance}
            columns={annotatorColumns}
            rowKey="user_id"
            pagination={{ pageSize: 10 }}
            size="small"
          />
        </div>
      )}
    </Card>
  )
}
