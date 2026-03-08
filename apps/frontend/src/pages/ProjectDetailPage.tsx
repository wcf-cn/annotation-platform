import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Card, Row, Col, Button, Statistic, Tabs, Table, Tag, Space, message, Modal, Form, Input, Select, DatePicker, Transfer, Upload } from 'antd'
import type { TransferProps } from 'antd'
import { ArrowLeftOutlined, PlusOutlined, EditOutlined, DeleteOutlined, UploadOutlined } from '@ant-design/icons'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { projectsApi } from '../api/projects'
import { tasksApi } from '../api/tasks'
import { imagesApi } from '../api/images'
import { usersApi } from '../api/users'
import type { Project, Task, Image, User, TaskCreate } from '../types'
import dayjs from 'dayjs'

export default function ProjectDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [activeTab, setActiveTab] = useState('tasks')
  const [isTaskModalOpen, setIsTaskModalOpen] = useState(false)
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false)
  const [taskForm] = Form.useForm()
  const [uploadForm] = Form.useForm()
  const [selectedImageIds, setSelectedImageIds] = useState<string[]>([])

  const { data: project, isLoading: isProjectLoading } = useQuery({
    queryKey: ['project', id],
    queryFn: () => projectsApi.get(id!),
    enabled: !!id,
  })

  const { data: tasks } = useQuery({
    queryKey: ['tasks'],
    queryFn: () => tasksApi.list(),
  })

  const { data: images } = useQuery({
    queryKey: ['images', id],
    queryFn: () => imagesApi.list({ project_id: id, limit: 100 }),
    enabled: !!id,
  })

  const { data: users } = useQuery({
    queryKey: ['users'],
    queryFn: () => usersApi.list({}),
  })

  const projectTasks = tasks?.filter((t: Task) => t.project_id === id) || []
  const projectImages = images || []

  const createTaskMutation = useMutation({
    mutationFn: tasksApi.create,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      message.success('任务创建成功')
      setIsTaskModalOpen(false)
      taskForm.resetFields()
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

  const uploadMutation = useMutation({
    mutationFn: ({ file, projectId }: { file: File; projectId: string }) =>
      imagesApi.upload(file, projectId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['images', id] })
      message.success('图片上传成功')
    },
    onError: (error: any) => {
      if (error?.response?.data?.detail) {
        message.error(error.response.data.detail)
      } else {
        message.error('上传图片失败')
      }
    },
  })

  const deleteProjectMutation = useMutation({
    mutationFn: () => projectsApi.delete(id!),
    onSuccess: () => {
      message.success('项目已删除')
      navigate('/projects')
    },
    onError: () => message.error('删除项目失败'),
  })

  const handleCreateTask = async () => {
    const values = await taskForm.validateFields()
    const taskData: TaskCreate = {
      name: values.name,
      description: values.description,
      project_id: id!,
      assignee_id: values.assignee_id,
      reviewer_id: values.reviewer_id,
      due_date: values.due_date?.toISOString(),
      image_ids: selectedImageIds,
      priority: values.priority || 0,
    }
    createTaskMutation.mutate(taskData)
  }

  const handleUpload = async () => {
    const values = await uploadForm.validateFields()
    const file = values.file
    if (!file) {
      message.error('请选择图片文件')
      return
    }
    uploadMutation.mutate({ file, projectId: id! })
  }

  const handleDeleteProject = () => {
    Modal.confirm({
      title: '删除项目',
      content: '确定要删除这个项目吗？删除后无法恢复。',
      onOk: () => deleteProjectMutation.mutate(),
    })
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

  const taskColumns = [
    {
      title: '名称',
      dataIndex: 'name',
      key: 'name',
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
      title: '审核员',
      dataIndex: 'reviewer_id',
      key: 'reviewer_id',
      render: (reviewerId: string) => {
        const user = users?.find((u: User) => u.id === reviewerId)
        return user?.username || '-'
      },
    },
    {
      title: '截止日期',
      dataIndex: 'due_date',
      key: 'due_date',
      render: (date: string) => date ? dayjs(date).format('YYYY-MM-DD') : '-',
    },
    {
      title: '操作',
      key: 'actions',
      render: (_: unknown, record: Task) => (
        <Space>
          <Button size="small" onClick={() => navigate(`/annotate/${record.id}`)}>
            开始标注
          </Button>
        </Space>
      ),
    },
  ]

  const imageColumns = [
    {
      title: '文件名',
      dataIndex: 'original_filename',
      key: 'original_filename',
    },
    {
      title: '尺寸',
      key: 'dimensions',
      render: (_: unknown, record: Image) => `${record.width} × ${record.height}`,
    },
    {
      title: '格式',
      dataIndex: 'format',
      key: 'format',
    },
    {
      title: '上传时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (date: string) => dayjs(date).format('YYYY-MM-DD HH:mm'),
    },
  ]

  const imageOptions = projectImages.map((img: Image) => ({
    key: img.id,
    title: img.original_filename,
  }))

  const handleImageTransferChange: TransferProps['onChange'] = (targetKeys) => {
    setSelectedImageIds(targetKeys as string[])
  }

  if (isProjectLoading) {
    return <div style={{ padding: 24 }}>加载中...</div>
  }

  if (!project) {
    return <div style={{ padding: 24 }}>项目不存在</div>
  }

  return (
    <div>
      <div style={{ marginBottom: 16 }}>
        <Button icon={<ArrowLeftOutlined />} onClick={() => navigate('/projects')}>
          返回项目列表
        </Button>
      </div>

      <Card>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16 }}>
          <div>
            <h1 style={{ margin: 0 }}>{project.name}</h1>
            <p style={{ color: '#666', margin: '8px 0 0' }}>{project.description}</p>
          </div>
          <Space>
            <Button icon={<EditOutlined />}>编辑</Button>
            <Button danger icon={<DeleteOutlined />} onClick={handleDeleteProject}>
              删除
            </Button>
          </Space>
        </div>

        <Row gutter={16} style={{ marginBottom: 24 }}>
          <Col span={6}>
            <Card>
              <Statistic title="任务数" value={project.stats?.task_count || 0} />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic title="图片数" value={project.stats?.image_count || 0} />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic title="标注数" value={project.stats?.annotation_count || 0} />
            </Card>
          </Col>
          <Col span={6}>
            <Card>
              <Statistic title="待审核" value={project.stats?.pending_review_count || 0} />
            </Card>
          </Col>
        </Row>

        <div style={{ marginBottom: 16 }}>
          <Space>
            <Button type="primary" icon={<PlusOutlined />} onClick={() => setIsTaskModalOpen(true)}>
              创建任务
            </Button>
            <Button icon={<UploadOutlined />} onClick={() => setIsUploadModalOpen(true)}>
              上传图片
            </Button>
          </Space>
        </div>

        <Tabs
          activeKey={activeTab}
          onChange={setActiveTab}
          items={[
            {
              key: 'tasks',
              label: '任务列表',
              children: (
                <Table
                  columns={taskColumns}
                  dataSource={projectTasks}
                  rowKey="id"
                  pagination={{ pageSize: 10 }}
                />
              ),
            },
            {
              key: 'images',
              label: '图片列表',
              children: (
                <Table
                  columns={imageColumns}
                  dataSource={projectImages}
                  rowKey="id"
                  pagination={{ pageSize: 10 }}
                />
              ),
            },
          ]}
        />
      </Card>

      <Modal
        title="创建任务"
        open={isTaskModalOpen}
        onOk={handleCreateTask}
        onCancel={() => {
          setIsTaskModalOpen(false)
          taskForm.resetFields()
          setSelectedImageIds([])
        }}
        confirmLoading={createTaskMutation.isPending}
        width={600}
      >
        <Form form={taskForm} layout="vertical">
          <Form.Item
            name="name"
            label="任务名称"
            rules={[{ required: true, message: '请输入任务名称' }]}
          >
            <Input placeholder="任务名称" />
          </Form.Item>

          <Form.Item name="description" label="描述">
            <Input.TextArea placeholder="任务描述" rows={2} />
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

          <Form.Item label="关联图片">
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
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="上传图片"
        open={isUploadModalOpen}
        onOk={handleUpload}
        onCancel={() => {
          setIsUploadModalOpen(false)
          uploadForm.resetFields()
        }}
        confirmLoading={uploadMutation.isPending}
      >
        <Form form={uploadForm} layout="vertical">
          <Form.Item
            name="file"
            label="选择图片"
            rules={[{ required: true, message: '请选择图片文件' }]}
          >
            <Upload
              accept="image/*"
              maxCount={1}
              beforeUpload={(file) => {
                uploadForm.setFieldValue('file', file)
                return false
              }}
              onRemove={() => uploadForm.setFieldValue('file', undefined)}
            >
              <Button>选择文件</Button>
            </Upload>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
