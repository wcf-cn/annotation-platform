import { Bell } from 'lucide-react'
import { Badge, Dropdown, List, Typography, Space, Tag, Empty, Button } from 'antd'
import { useNavigate } from 'react-router-dom'
import { useNotificationStore } from '../stores/notification'
import type { Notification } from '../stores/notification'

const { Text, Title } = Typography

const typeColors: Record<Notification['type'], string> = {
  info: 'blue',
  success: 'green',
  warning: 'orange',
  error: 'red',
}

const typeLabels: Record<Notification['type'], string> = {
  info: '信息',
  success: '成功',
  warning: '警告',
  error: '错误',
}

function formatTime(timestamp: string): string {
  const date = new Date(timestamp)
  const now = new Date()
  const diff = now.getTime() - date.getTime()
  const minutes = Math.floor(diff / 60000)
  const hours = Math.floor(diff / 3600000)
  const days = Math.floor(diff / 86400000)

  if (minutes < 1) return '刚刚'
  if (minutes < 60) return `${minutes}分钟前`
  if (hours < 24) return `${hours}小时前`
  return `${days}天前`
}

export function NotificationBell() {
  const navigate = useNavigate()
  const { notifications, unreadCount, markAsRead, markAllAsRead, clearNotifications } = useNotificationStore()

  const handleNotificationClick = (notification: Notification) => {
    markAsRead(notification.id)
    // Navigate based on notification type
    if (notification.data?.project_id) {
      navigate(`/projects/${notification.data.project_id}`)
    } else if (notification.data?.task_id) {
      navigate(`/tasks/${notification.data.task_id}`)
    }
  }

  const dropdownContent = (
    <div style={{ width: 360, maxHeight: 480, overflow: 'hidden' }}>
      <div style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Title level={5} style={{ margin: 0 }}>通知</Title>
        <Space>
          <Button type="link" size="small" onClick={markAllAsRead}>
            全部已读
          </Button>
          <Button type="link" size="small" onClick={clearNotifications}>
            清空
          </Button>
        </Space>
      </div>
      <div style={{ maxHeight: 400, overflow: 'auto' }}>
        {notifications.length === 0 ? (
          <Empty description="暂无通知" style={{ padding: 40 }} />
        ) : (
          <List
            dataSource={notifications}
            renderItem={(item) => (
              <List.Item
                style={{
                  padding: '12px 16px',
                  cursor: 'pointer',
                  backgroundColor: item.read ? 'transparent' : '#f6ffed',
                }}
                onClick={() => handleNotificationClick(item)}
              >
                <List.Item.Meta
                  title={
                    <Space>
                      <Tag color={typeColors[item.type]}>{typeLabels[item.type]}</Tag>
                      <Text strong={!item.read}>{item.title}</Text>
                    </Space>
                  }
                  description={
                    <div>
                      <Text type="secondary" style={{ fontSize: 12 }}>
                        {formatTime(item.timestamp)}
                      </Text>
                      <br />
                      <Text>{item.message}</Text>
                    </div>
                  }
                />
              </List.Item>
            )}
          />
        )}
      </div>
    </div>
  )

  return (
    <Dropdown dropdownRender={() => dropdownContent} trigger={['click']} placement="bottomRight">
      <Badge count={unreadCount} size="small" offset={[-2, 2]}>
        <Bell style={{ cursor: 'pointer', fontSize: 20 }} />
      </Badge>
    </Dropdown>
  )
}
