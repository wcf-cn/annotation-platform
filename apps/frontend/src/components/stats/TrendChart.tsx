import { Card } from 'antd'
import { Line, Column } from '@ant-design/charts'

interface TrendData {
  date: string
  count: number
}

interface Props {
  data?: TrendData[]
  title?: string
  type?: 'line' | 'column'
  loading?: boolean
  xField?: string
  yField?: string
}

export function TrendChart({
  data,
  title = '趋势图',
  type = 'line',
  loading,
  xField = 'date',
  yField = 'count',
}: Props) {
  if (!data || data.length === 0) {
    return (
      <Card title={title} loading={loading}>
        <div style={{ textAlign: 'center', padding: 40, color: '#999' }}>暂无数据</div>
      </Card>
    )
  }

  const lineConfig = {
    data,
    xField,
    yField,
    point: {
      size: 4,
      shape: 'circle',
    },
    tooltip: {
      formatter: (datum: TrendData) => ({
        name: '数量',
        value: datum.count,
      }),
    },
    smooth: true,
  }

  const columnConfig = {
    data,
    xField,
    yField,
    tooltip: {
      formatter: (datum: TrendData) => ({
        name: '数量',
        value: datum.count,
      }),
    },
  }

  return (
    <Card title={title} loading={loading}>
      {type === 'line' ? <Line {...lineConfig} /> : <Column {...columnConfig} />}
    </Card>
  )
}
