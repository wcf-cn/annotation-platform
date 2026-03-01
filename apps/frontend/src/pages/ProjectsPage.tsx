import { useState } from 'react'
import { Table, Button, Modal, Form, Input, Select, Space, Tag, message } from 'antd'
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { projectsApi } from '../api/projects'
import type { Project, ProjectCreate } from '../types'

export default function ProjectsPage() {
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
      message.success('Project created successfully')
      setIsModalOpen(false)
      form.resetFields()
    },
    onError: () => message.error('Failed to create project'),
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<ProjectCreate> }) =>
      projectsApi.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      message.success('Project updated successfully')
      setIsModalOpen(false)
      setEditingProject(null)
      form.resetFields()
    },
    onError: () => message.error('Failed to update project'),
  })

  const deleteMutation = useMutation({
    mutationFn: projectsApi.delete,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      message.success('Project deleted successfully')
    },
    onError: () => message.error('Failed to delete project'),
  })

  const handleCreate = () => {
    setEditingProject(null)
    form.resetFields()
    setIsModalOpen(true)
  }

  const handleEdit = (project: Project) => {
    setEditingProject(project)
    form.setFieldsValue({
      name: project.name,
      description: project.description,
      annotation_types: project.annotation_types,
    })
    setIsModalOpen(true)
  }

  const handleDelete = (id: string) => {
    Modal.confirm({
      title: 'Delete Project',
      content: 'Are you sure you want to delete this project?',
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

  const columns = [
    {
      title: 'Name',
      dataIndex: 'name',
      key: 'name',
    },
    {
      title: 'Description',
      dataIndex: 'description',
      key: 'description',
      ellipsis: true,
    },
    {
      title: 'Annotation Types',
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
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag color={status === 'active' ? 'green' : 'default'}>{status}</Tag>
      ),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (_: unknown, record: Project) => (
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
        <h1 style={{ margin: 0 }}>Projects</h1>
        <Button type="primary" icon={<PlusOutlined />} onClick={handleCreate}>
          New Project
        </Button>
      </div>

      <Table
        columns={columns}
        dataSource={projects}
        rowKey="id"
        loading={isLoading}
      />

      <Modal
        title={editingProject ? 'Edit Project' : 'New Project'}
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
            label="Name"
            rules={[{ required: true, message: 'Please enter project name' }]}
          >
            <Input placeholder="Project name" />
          </Form.Item>

          <Form.Item name="description" label="Description">
            <Input.TextArea placeholder="Project description" rows={3} />
          </Form.Item>

          <Form.Item
            name="annotation_types"
            label="Annotation Types"
            rules={[{ required: true, message: 'Please select at least one type' }]}
          >
            <Select
              mode="multiple"
              placeholder="Select annotation types"
              options={[
                { value: 'bbox', label: 'Bounding Box' },
                { value: 'polygon', label: 'Polygon' },
                { value: 'keypoint', label: 'Keypoint' },
                { value: 'classification', label: 'Classification' },
              ]}
            />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
