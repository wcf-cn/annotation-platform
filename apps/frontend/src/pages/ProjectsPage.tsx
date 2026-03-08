import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Table, Button, Modal, Form, Input, Select, Space, Tag, message } from 'antd'
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { projectsApi } from '../api/projects'
import type { Project, ProjectCreate } from '../types'

export default function ProjectsPage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [editingProject, setEditingProject] = useState<Project | null>(null)
  const [form] = Form.useForm()

  const { data: projects, isLoading } = useQuery({
    queryKey: ['projects'],
    queryFn: () => projectsApi.list(),
  })

  const createMutation = useMutation({
    mutationFn: projectsApi.create,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      message.success('项目创建成功')
      setIsModalOpen(false)
      form.resetFields()
    },
    onError: (error: any) => {
      if (error?.response?.status === 403) {
        message.error("您没有权限创建项目，请联系管理员")
      } else {
        message.error('创建项目失败')
      }
    },
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<ProjectCreate> }) =>
      projectsApi.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      message.success('项目更新成功')
      setIsModalOpen(false)
      setEditingProject(null)
      form.resetFields()
    },
    onError: (error: any) => {
      if (error?.response?.status === 403) {
        message.error("您没有权限更新项目，请联系管理员")
      } else {
        message.error('更新项目失败')
      }
    },
  })

  const deleteMutation = useMutation({
    mutationFn: projectsApi.delete,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      message.success('项目删除成功')
    },
    onError: () => message.error('删除项目失败'),
  })

  const handleCreate = () => {
    setEditingProject(null)
    form.resetFields()
    setIsModalOpen(true)
  }

  const handleEdit = (project: Project, e: React.MouseEvent) => {
    e.stopPropagation()
    setEditingProject(project)
    form.setFieldsValue({
      name: project.name,
      description: project.description,
      annotation_types: project.annotation_types,
    })
    setIsModalOpen(true)
  }

  const handleDelete = (id: string, e: React.MouseEvent) => {
    e.stopPropagation()
    Modal.confirm({
      title: '删除项目',
      content: '确定要删除这个项目吗？删除后无法恢复。',
      onOk: () => deleteMutation.mutate(id),
    })
  }

  const handleSubmit = async () => {
    const values = await form.validateFields()
    const projectData: ProjectCreate = {
      name: values.name,
      description: values.description,
      annotation_types: values.annotation_types,
      label_schema: { categories: [] },
    }

    if (editingProject) {
      updateMutation.mutate({ id: editingProject.id, data: projectData })
    } else {
      createMutation.mutate(projectData)
    }
  }

  const handleRowClick = (record: Project) => {
    navigate(`/projects/${record.id}`)
  }

  const columns = [
    {
      title: '名称',
      dataIndex: 'name',
      key: 'name',
      render: (name: string) => (
        <a style={{ fontWeight: 500 }}>{name}</a>
      ),
    },
    {
      title: '描述',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
    },
    {
      title: '标注类型',
      dataIndex: 'annotation_types',
      key: 'annotation_types',
      render: (types: string[]) => (
        <>
          {types?.map((type) => (
            <Tag key={type} color="blue">
              {type}
            </Tag>
          ))}
        </>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag color={status === 'active' ? 'green' : 'default'}>{status}</Tag>
      ),
    },
    {
      title: '操作',
      key: 'actions',
      render: (_: unknown, record: Project) => (
        <Space>
          <Button icon={<EditOutlined />} onClick={(e) => handleEdit(record, e)} />
          <Button
            icon={<DeleteOutlined />}
            danger
            onClick={(e) => handleDelete(record.id, e)}
          />
        </Space>
      ),
    },
  ]

  return (
    <div>
      <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
        <h1 style={{ margin: 0 }}>项目管理</h1>
        <Button type="primary" icon={<PlusOutlined />} onClick={handleCreate}>
          新建项目
        </Button>
      </div>

      <Table
        columns={columns}
        dataSource={projects}
        rowKey="id"
        loading={isLoading}
        onRow={(record) => ({
          onClick: () => handleRowClick(record),
          style: { cursor: 'pointer' },
        })}
      />

      <Modal
        title={editingProject ? '编辑项目' : '新建项目'}
        open={isModalOpen}
        onOk={handleSubmit}
        onCancel={() => {
          setIsModalOpen(false)
          setEditingProject(null)
          form.resetFields()
        }}
        confirmLoading={createMutation.isPending || updateMutation.isPending}
      >
        <Form form={form} layout="vertical">
          <Form.Item
            name="name"
            label="名称"
            rules={[{ required: true, message: '请输入项目名称' }]}
          >
            <Input placeholder="项目名称" />
          </Form.Item>

          <Form.Item name="description" label="描述">
            <Input.TextArea placeholder="项目描述" rows={3} />
          </Form.Item>

          <Form.Item
            name="annotation_types"
            label="标注类型"
            rules={[{ required: true, message: '请至少选择一种类型' }]}
          >
            <Select
              mode="multiple"
              placeholder="选择标注类型"
              options={[
                { value: 'bbox', label: '边界框' },
                { value: 'polygon', label: '多边形' },
                { value: 'keypoint', label: '关键点' },
                { value: 'classification', label: '分类' },
              ]}
            />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
