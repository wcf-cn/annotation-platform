import { useState } from 'react'
import { Table, Button, Modal, Form, Input, Select, Space, Tag, message, Progress } from 'antd'
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { tasksApi } from '../api/tasks'
import { projectsApi } from '../api/projects'
import type { Task, TaskCreate } from '../types'

export default function TasksPage() {
  const queryClient = useQueryClient()
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [editingTask, setEditingTask] = useState<Task | null>(null)
  const [form] = Form.useForm()

  const { data: tasks, isLoading } = useQuery({
    queryKey: ['tasks'],
    queryFn: () => tasksApi.list(),
  })

  const { data: projects } = useQuery({
    queryKey: ['projects'],
    queryFn: () => projectsApi.list(),
  })

  const createMutation = useMutation({
    mutationFn: tasksApi.create,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      message.success('Task created successfully')
      setIsModalOpen(false)
      form.resetFields()
    },
    onError: () => message.error('Failed to create task'),
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<TaskCreate> }) =>
      tasksApi.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      message.success('Task updated successfully')
      setIsModalOpen(false)
      setEditingTask(null)
      form.resetFields()
    },
    onError: () => message.error('Failed to update task'),
  })

  const deleteMutation = useMutation({
    mutationFn: tasksApi.delete,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      message.success('Task deleted successfully')
    },
    onError: () => message.error('Failed to delete task'),
  })

  const handleCreate = () => {
    setEditingTask(null)
    form.resetFields()
    setIsModalOpen(true)
  }

  const handleEdit = (task: Task) => {
    setEditingTask(task)
    form.setFieldsValue({
      name: task.name,
      description: task.description,
      project_id: task.project_id,
      status: task.status,
      priority: task.priority,
    })
    setIsModalOpen(true)
  }

  const handleDelete = (id: string) => {
    Modal.confirm({
      title: 'Delete Task',
      content: 'Are you sure you want to delete this task?',
      onOk: () => deleteMutation.mutate(id),
    })
  }

  const handleSubmit = async () => {
    const values = await form.validateFields()
    const taskData: TaskCreate = {
      name: values.name,
      description: values.description,
      project_id: values.project_id,
      priority: values.priority || 0,
    }

    if (editingTask) {
      updateMutation.mutate({ id: editingTask.id, data: taskData })
    } else {
      createMutation.mutate(taskData)
    }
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
      title: 'Name',
      dataIndex: 'name',
      key: 'name',
    },
    {
      title: 'Project',
      dataIndex: 'project_id',
      key: 'project_id',
      render: (projectId: string) => {
        const project = projects?.find((p) => p.id === projectId)
        return project?.name || projectId
      },
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag color={getStatusColor(status)}>{status}</Tag>
      ),
    },
    {
      title: 'Priority',
      dataIndex: 'priority',
      key: 'priority',
      render: (priority: number) => (
        <Tag color={priority > 5 ? 'red' : priority > 2 ? 'orange' : 'default'}>
          P{priority}
        </Tag>
      ),
    },
    {
      title: 'Progress',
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
      title: 'Actions',
      key: 'actions',
      render: (_: unknown, record: Task) => (
        <Space>
          <Button icon={<EditOutlined />} onClick={() => handleEdit(record)} />
          <Button
            icon={<DeleteOutlined />}
            danger
            onClick={() => handleDelete(record.id)}
          />
        </Space>
      ),
    },
  ]

  return (
    <div>
      <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
        <h1 style={{ margin: 0 }}>Tasks</h1>
        <Button type="primary" icon={<PlusOutlined />} onClick={handleCreate}>
          New Task
        </Button>
      </div>

      <Table
        columns={columns}
        dataSource={tasks}
        rowKey="id"
        loading={isLoading}
      />

      <Modal
        title={editingTask ? 'Edit Task' : 'New Task'}
        open={isModalOpen}
        onOk={handleSubmit}
        onCancel={() => {
          setIsModalOpen(false)
          setEditingTask(null)
          form.resetFields()
        }}
        confirmLoading={createMutation.isPending || updateMutation.isPending}
      >
        <Form form={form} layout="vertical">
          <Form.Item
            name="name"
            label="Name"
            rules={[{ required: true, message: 'Please enter task name' }]}
          >
            <Input placeholder="Task name" />
          </Form.Item>

          <Form.Item name="description" label="Description">
            <Input.TextArea placeholder="Task description" rows={3} />
          </Form.Item>

          <Form.Item
            name="project_id"
            label="Project"
            rules={[{ required: true, message: 'Please select a project' }]}
          >
            <Select
              placeholder="Select project"
              options={projects?.map((p) => ({ value: p.id, label: p.name }))}
            />
          </Form.Item>

          <Form.Item name="priority" label="Priority" initialValue={0}>
            <Select
              options={[
                { value: 0, label: 'P0 - Normal' },
                { value: 1, label: 'P1 - Low' },
                { value: 2, label: 'P2 - Medium' },
                { value: 3, label: 'P3 - High' },
                { value: 4, label: 'P4 - Urgent' },
                { value: 5, label: 'P5 - Critical' },
              ]}
            />
          </Form.Item>

          {editingTask && (
            <Form.Item name="status" label="Status">
              <Select
                options={[
                  { value: 'pending', label: 'Pending' },
                  { value: 'in_progress', label: 'In Progress' },
                  { value: 'completed', label: 'Completed' },
                  { value: 'reviewed', label: 'Reviewed' },
                ]}
              />
            </Form.Item>
          )}
        </Form>
      </Modal>
    </div>
  )
}
