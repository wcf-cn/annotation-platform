import { useEffect, useState } from 'react'
import { Table, Button, Modal, Input, message, Tag, Space, Card } from 'antd'
import { CheckOutlined, CloseOutlined } from '@ant-design/icons'
import type { ColumnsType } from 'antd/es/table'
import { adminApi, RegistrationRequestItem } from '../api/admin'
import { useAuthStore } from '../stores/auth'

export default function RegistrationRequestsPage() {
  const [requests, setRequests] = useState<RegistrationRequestItem[]>([])
  const [loading, setLoading] = useState(false)
  const [rejectModalVisible, setRejectModalVisible] = useState(false)
  const [approveModalVisible, setApproveModalVisible] = useState(false)
  const [selectedRequest, setSelectedRequest] = useState<RegistrationRequestItem | null>(null)
  const [adminNote, setAdminNote] = useState('')
  const { user } = useAuthStore()

  useEffect(() => {
    if (user?.role !== 'admin') {
      return
    }
    loadRequests()
  }, [user])

  const loadRequests = async () => {
    setLoading(true)
    try {
      const data = await adminApi.getRegistrationRequests('pending')
      setRequests(data)
    } catch (error) {
      message.error('Failed to load registration requests')
    } finally {
      setLoading(false)
    }
  }

  const handleApprove = async () => {
    if (!selectedRequest) return
    try {
      await adminApi.approveRegistrationRequest(selectedRequest.id, adminNote)
      message.success('Registration request approved')
      setApproveModalVisible(false)
      setSelectedRequest(null)
      setAdminNote('')
      loadRequests()
    } catch (error: any) {
      const detail = error?.response?.data?.detail
      message.error(detail || 'Failed to approve request')
    }
  }

  const handleReject = async () => {
    if (!selectedRequest) return
    try {
      await adminApi.rejectRegistrationRequest(selectedRequest.id, adminNote)
      message.success('Registration request rejected')
      setRejectModalVisible(false)
      setSelectedRequest(null)
      setAdminNote('')
      loadRequests()
    } catch (error: any) {
      const detail = error?.response?.data?.detail
      message.error(detail || 'Failed to reject request')
    }
  }

  const columns: ColumnsType<RegistrationRequestItem> = [
    {
      title: 'Username',
      dataIndex: 'username',
      key: 'username',
    },
    {
      title: 'Email',
      dataIndex: 'email',
      key: 'email',
    },
    {
      title: 'Reason',
      dataIndex: 'reason',
      key: 'reason',
      render: (text: string) => text || '-',
    },
    {
      title: 'Submitted At',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (text: string) => new Date(text).toLocaleString(),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (_, record) => (
        <Space>
          <Button
            type="primary"
            icon={<CheckOutlined />}
            size="small"
            onClick={() => {
              setSelectedRequest(record)
              setApproveModalVisible(true)
            }}
          >
            Approve
          </Button>
          <Button
            danger
            icon={<CloseOutlined />}
            size="small"
            onClick={() => {
              setSelectedRequest(record)
              setRejectModalVisible(true)
            }}
          >
            Reject
          </Button>
        </Space>
      ),
    },
  ]

  if (user?.role !== 'admin') {
    return (
      <Card>
        <p>You don't have permission to view this page.</p>
      </Card>
    )
  }

  return (
    <div>
      <Card title="Pending Registration Requests">
        <Table
          columns={columns}
          dataSource={requests}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 10 }}
        />
      </Card>

      <Modal
        title="Approve Registration Request"
        open={approveModalVisible}
        onOk={handleApprove}
        onCancel={() => {
          setApproveModalVisible(false)
          setSelectedRequest(null)
          setAdminNote('')
        }}
        okText="Approve"
      >
        <p>
          Approve registration request for <strong>{selectedRequest?.username}</strong>?
        </p>
        <Input.TextArea
          placeholder="Admin note (optional)"
          value={adminNote}
          onChange={(e) => setAdminNote(e.target.value)}
          rows={3}
        />
      </Modal>

      <Modal
        title="Reject Registration Request"
        open={rejectModalVisible}
        onOk={handleReject}
        onCancel={() => {
          setRejectModalVisible(false)
          setSelectedRequest(null)
          setAdminNote('')
        }}
        okText="Reject"
        okButtonProps={{ danger: true }}
      >
        <p>
          Reject registration request for <strong>{selectedRequest?.username}</strong>?
        </p>
        <Input.TextArea
          placeholder="Rejection reason (optional)"
          value={adminNote}
          onChange={(e) => setAdminNote(e.target.value)}
          rows={3}
        />
      </Modal>
    </div>
  )
}
