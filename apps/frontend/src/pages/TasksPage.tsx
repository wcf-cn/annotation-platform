import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Table, Button, Modal, Form, Input, Select, Space, Tag, message, Progress, DatePicker, Transfer, Row, Col } from 'antd'
import type { TransferProps } from 'antd'
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { tasksApi } from '../api/tasks'
import { projectsApi } from '../api/projects'
import { imagesApi } from '../api/images'
import { usersApi } from '../api/users'
import type { Task, TaskCreate, Project, Image, User } from '../types'
import dayjs from 'dayjs'

export default function TasksPage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [editingTask, setEditingTask] = useState<Task | null>(null)
  const [form] = Form.useForm()
  const [selectedProjectId, setSelectedProjectId] = useState<string | undefined>()
  const [selectedImageIds, setSelectedImageIds] = useState<string[]>([])

  const { data: tasks, isLoading } = useQuery({
    queryKey: ['tasks'],
    queryFn: () => tasksApi.list(),
  })

  const { data: projects } = useQuery({
    queryKey: ['projects'],
    queryFn: () => projectsApi.list(),
  })

  const { data: users } = useQuery({
    queryKey: ['users'],
    queryFn: () => usersApi.list({}),
  })

  const { data: projectImages } = useQuery({
    queryKey: ['images', selectedProjectId],
    queryFn: () => imagesApi.list({ project_id: selectedProjectId, limit: 100 }),
    enabled: !!selectedProjectId,
  })

  const createMutation = useMutation({
    mutationFn: tasksApi.create,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      message.success('任务创建成功')
      setIsModalOpen(false)
      form.resetFields()
      setSelectedProjectId(undefined)
      setSelectedImageIds([])
    },
    onError: (error: any) => {
      if (error?.response?.data?.detail) {
        message.error(error.response.data.detail)
      } else {
        message.error('创建任务失败')
      }
    },
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<TaskCreate> }) =>
      tasksApi.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      message.success('任务更新成功')
      setIsModalOpen(false)
      setEditingTask(null)
      form.resetFields()
      setSelectedProjectId(undefined)
      setSelectedImageIds([])
    },
    onError: () => message.error('更新任务失败'),
  })

  const deleteMutation = useMutation({
    mutationFn: tasksApi.delete,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      message.success('任务删除成功')
    },
    onError: () => message.error('删除任务失败'),
  })

  const handleCreate = () => {
    setEditingTask(null)
    form.resetFields()
    setSelectedProjectId(undefined)
    setSelectedImageIds([])
    setIsModalOpen(true)
  }

  const handleEdit = (task: Task) => {
    setEditingTask(task)
    setSelectedProjectId(task.project_id)
    setSelectedImageIds(task.task_images?.map(ti => ti.image_id) || [])
    form.setFieldsValue({
      name: task.name,
      description: task.description,
      project_id: task.project_id,
      assignee_id: task.assignee_id,
      reviewer_id: task.reviewer_id,
      status: task.status,
      priority: task.priority,
      due_date: task.due_date ? dayjs(task.due_date) : undefined,
    })
    setIsModalOpen(true)
  }

  const handleDelete = (id: string) => {
    Modal.confirm({
      title: '删除任务',
      content: '确定要删除这个任务吗？',
      onOk: () => deleteMutation.mutate(id),
    })
  }

  const handleSubmit = async () => {
    const values = await form.validateFields()
    const taskData: TaskCreate = {
      name: values.name,
      description: values.description,
      project_id: values.project_id,
      assignee_id: values.assignee_id,
      reviewer_id: values.reviewer_id,
      due_date: values.due_date?.toISOString(),
      image_ids: selectedImageIds,
      priority: values.priority || 0,
    }

    if (editingTask) {
      updateMutation.mutate({ id: editingTask.id, data: taskData })
    } else {
      createMutation.mutate(taskData)
    }
  }

  const handleProjectChange = (projectId: string) => {
    setSelectedProjectId(projectId)
    setSelectedImageIds([])
  }

  const getStatusColor = (status: string) => {
    const colors: Record<string, string> = {
      pending: 'default',
      in_progress: 'processing',
      completed: 'success',
      reviewed: 'cyan',
    }
    return colors[status] || 'default'
  }

  const columns = [
    {
      title: '名称',
      dataIndex: 'name',
      key: 'name',
    },
    {
      title: '项目',
      dataIndex: 'project_id',
      key: 'project_id',
      render: (projectId: string) => {
        const project = projects?.find((p: Project) => p.id === projectId)
        return project?.name || projectId
      },
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag color={getStatusColor(status)}>{status}</Tag>
      ),
    },
    {
      title: '标注员',
      dataIndex: 'assignee_id',
      key: 'assignee_id',
      render: (assigneeId: string) => {
        const user = users?.find((u: User) => u.id === assigneeId)
        return user?.username || '-'
      },
    },
    {
      title: '优先级',
      dataIndex: 'priority',
      key: 'priority',
      render: (priority: number) => (
        <Tag color={priority > 5 ? 'red' : priority > 2 ? 'orange' : 'default'}>
          P{priority}
        </Tag>
      ),
    },
    {
      title: '进度',
      key: 'progress',
      render: (_: unknown, record: Task) => {
        const images = record.task_images || []
        const completed = images.filter((ti) => ti.status === 'annotated' || ti.status === 'reviewed').length
        const total = images.length
        const percent = total > 0 ? Math.round((completed / total) * 100) : 0
        return (
          <Progress
            percent={percent}
            size="small"
            status={percent === 100 ? 'success' : 'active'}
          />
        )
      },
    },
    {
      title: '操作',
      key: 'actions',
      render: (_: unknown, record: Task) => (
        <Space>
          <Button size="small" onClick={() => navigate(`/annotate/${record.id}`)}>
            标注
          </Button>
          <Button icon={<EditOutlined />} size="small" onClick={() => handleEdit(record)} />
          <Button
            icon={<DeleteOutlined />}
            danger
            size="small"
            onClick={() => handleDelete(record.id)}
          />
        </Space>
      ),
    },
  ]

  const imageOptions = (projectImages || []).map((img: Image) => ({
    key: img.id,
    title: img.original_filename,
  }))

  const handleImageTransferChange: TransferProps['onChange'] = (targetKeys) => {
    setSelectedImageIds(targetKeys as string[])
  }

  return (
    <div>
      <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
        <h1 style={{ margin: 0 }}>任务管理</h1>
        <Button type="primary" icon={<PlusOutlined />} onClick={handleCreate}>
          新建任务
        </Button>
      </div>

      <Table
        columns={columns}
        dataSource={tasks}
        rowKey="id"
        loading={isLoading}
      />

      <Modal
        title={editingTask ? '编辑任务' : '新建任务'}
        open={isModalOpen}
        onOk={handleSubmit}
        onCancel={() => {
          setIsModalOpen(false)
          setEditingTask(null)
          form.resetFields()
          setSelectedProjectId(undefined)
          setSelectedImageIds([])
        }}
        confirmLoading={createMutation.isPending || updateMutation.isPending}
        width={600}
      >
        <Form form={form} layout="vertical">
          <Form.Item
            name="name"
            label="名称"
            rules={[{ required: true, message: '请输入任务名称' }]}
          >
            <Input placeholder="任务名称" />
          </Form.Item>

          <Form.Item name="description" label="描述">
            <Input.TextArea placeholder="任务描述" rows={2} />
          </Form.Item>

          <Form.Item
            name="project_id"
            label="项目"
            rules={[{ required: true, message: '请选择项目' }]}
          >
            <Select
              placeholder="选择项目"
              options={projects?.map((p: Project) => ({ value: p.id, label: p.name }))}
              onChange={handleProjectChange}
            />
          </Form.Item>

          <Row gutter={16}>
            <Col span={12}>
              <Form.Item name="assignee_id" label="标注员">
                <Select
                  allowClear
                  placeholder="选择标注员"
                  options={users?.filter((u: User) => u.role === 'annotator' || u.role === 'manager').map((u: User) => ({ value: u.id, label: u.username }))}
                />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="reviewer_id" label="审核员">
                <Select
                  allowClear
                  placeholder="选择审核员"
                  options={users?.filter((u: User) => u.role === 'reviewer' || u.role === 'manager').map((u: User) => ({ value: u.id, label: u.username }))}
                />
              </Form.Item>
            </Col>
          </Row>

          <Form.Item name="due_date" label="截止日期">
            <DatePicker style={{ width: '100%' }} />
          </Form.Item>

          <Form.Item name="priority" label="优先级" initialValue={0}>
            <Select
              options={[
                { value: 0, label: 'P0 - 普通' },
                { value: 1, label: 'P1 - 低' },
                { value: 2, label: 'P2 - 中' },
                { value: 3, label: 'P3 - 高' },
                { value: 4, label: 'P4 - 紧急' },
                { value: 5, label: 'P5 - 关键' },
              ]}
            />
          </Form.Item>

          {editingTask && (
            <Form.Item name="status" label="状态">
              <Select
                options={[
                  { value: 'pending', label: '待处理' },
                  { value: 'in_progress', label: '进行中' },
                  { value: 'completed', label: '已完成' },
                  { value: 'reviewed', label: '已审核' },
                ]}
              />
            </Form.Item>
          )}

          <Form.Item label="关联图片">
            {selectedProjectId ? (
              <Transfer
                dataSource={imageOptions}
                titles={['可选图片', '已选图片']}
                targetKeys={selectedImageIds}
                onChange={handleImageTransferChange}
                render={(item) => item.title}
                listStyle={{ width: 250, height: 200 }}
                showSearch
                filterOption={(input, item) =>
                  item.title.toLowerCase().includes(input.toLowerCase())
                }
              />
            ) : (
              <div style={{ color: '#999' }}>请先选择项目</div>
            )}
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
