import { List, Tag, Button, Popconfirm, Space } from 'antd'
import { DeleteOutlined, EditOutlined, EyeOutlined } from '@ant-design/icons'
import type { Annotation } from '../../types'

interface AnnotationListProps {
  annotations: Annotation[]
  selectedId?: string
  onSelect: (id: string) => void
  onDelete: (id: string) => void
  onReview?: (id: string, status: 'approved' | 'rejected') => void
}

export default function AnnotationList({
  annotations,
  selectedId,
  onSelect,
  onDelete,
  onReview,
}: AnnotationListProps) {
  const getTypeColor = (type: string) => {
    const colors: Record<string, string> = {
      bbox: 'blue',
      polygon: 'green',
      keypoint: 'orange',
      classification: 'purple',
    }
    return colors[type] || 'default'
  }

  const getStatusTag = (annotation: Annotation) => {
    if (!annotation.is_reviewed) return null
    return (
      <Tag color={annotation.review_status === 'approved' ? 'success' : 'error'}>
        {annotation.review_status}
      </Tag>
    )
  }

  return (
    <List
      dataSource={annotations}
      renderItem={(annotation) => (
        <List.Item
          onClick={() => onSelect(annotation.id)}
          style={{
            cursor: 'pointer',
            background: selectedId === annotation.id ? '#e6f7ff' : undefined,
            padding: '8px 12px',
            borderRadius: 4,
          }}
        >
          <div style={{ flex: 1 }}>
            <Space>
              <Tag color={getTypeColor(annotation.annotation_type)}>
                {annotation.annotation_type}
              </Tag>
              {getStatusTag(annotation)}
              {annotation.confidence && (
                <span style={{ color: '#999', fontSize: 12 }}>
                  {(annotation.confidence * 100).toFixed(0)}%
                </span>
              )}
            </Space>
          </div>
          <Space>
            {onReview && !annotation.is_reviewed && (
              <>
                <Button
                  size="small"
                  type="link"
                  onClick={(e) => {
                    e.stopPropagation()
                    onReview(annotation.id, 'approved')
                  }}
                >
                  Approve
                </Button>
                <Button
                  size="small"
                  type="link"
                  danger
                  onClick={(e) => {
                    e.stopPropagation()
                    onReview(annotation.id, 'rejected')
                  }}
                >
                  Reject
                </Button>
              </>
            )}
            <Popconfirm
              title="Delete annotation?"
              onConfirm={(e) => {
                e?.stopPropagation()
                onDelete(annotation.id)
              }}
              onCancel={(e) => e?.stopPropagation()}
            >
              <Button
                size="small"
                icon={<DeleteOutlined />}
                danger
                onClick={(e) => e.stopPropagation()}
              />
            </Popconfirm>
          </Space>
        </List.Item>
      )}
      style={{ maxHeight: 400, overflow: 'auto' }}
    />
  )
}
