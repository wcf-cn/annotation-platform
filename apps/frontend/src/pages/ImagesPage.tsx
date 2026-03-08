import { useState, useEffect } from 'react'
import { Upload, Card, Row, Col, Button, Modal, message, Select, Form } from 'antd'
import { PlusOutlined, DeleteOutlined, EyeOutlined } from '@ant-design/icons'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { imagesApi } from '../api/images'
import { projectsApi } from '../api/projects'
import type { Image, Project } from '../types'

export default function ImagesPage() {
  const queryClient = useQueryClient()
  const [previewImage, setPreviewImage] = useState<string | null>(null)
  const [imageUrls, setImageUrls] = useState<Record<string, string>>({})
  const [selectedProjectId, setSelectedProjectId] = useState<string | undefined>()
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false)
  const [uploadForm] = Form.useForm()

  const { data: projects } = useQuery({
    queryKey: ['projects'],
    queryFn: () => projectsApi.list(0, 100),
  })

  const { data: images, isLoading } = useQuery({
    queryKey: ['images', selectedProjectId],
    queryFn: () => imagesApi.list({ skip: 0, limit: 100, project_id: selectedProjectId }),
  })

  // Load image blob URLs
  useEffect(() => {
    if (!images) return

    const loadUrls = async () => {
      const urls: Record<string, string> = {}
      for (const image of images) {
        try {
          const url = await imagesApi.getFileUrl(image.id)
          urls[image.id] = url
        } catch (error) {
          console.error(`Failed to load image ${image.id}:`, error)
        }
      }
      setImageUrls(urls)
    }

    loadUrls()

    // Cleanup blob URLs on unmount
    return () => {
      Object.values(imageUrls).forEach(url => {
        URL.revokeObjectURL(url)
      })
    }
  }, [images])

  const uploadMutation = useMutation({
    mutationFn: ({ file, projectId }: { file: File; projectId: string }) =>
      imagesApi.upload(file, projectId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['images'] })
      message.success('图片上传成功')
      setIsUploadModalOpen(false)
      uploadForm.resetFields()
    },
    onError: (error: any) => {
      if (error?.response?.status === 403) {
        message.error("您没有权限上传图片，请联系管理员")
      } else if (error?.response?.data?.detail) {
        message.error(error.response.data.detail)
      } else {
        message.error('上传图片失败')
      }
    },
  })

  const deleteMutation = useMutation({
    mutationFn: imagesApi.delete,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['images'] })
      message.success('图片删除成功')
    },
    onError: () => message.error('删除图片失败'),
  })

  const handleUpload = async () => {
    const values = await uploadForm.validateFields()
    const file = values.file
    if (!file) {
      message.error('请选择要上传的图片')
      return
    }
    uploadMutation.mutate({ file, projectId: values.project_id })
  }

  const handleDelete = (id: string) => {
    Modal.confirm({
      title: '删除图片',
      content: '确定要删除这张图片吗？',
      onOk: () => deleteMutation.mutate(id),
    })
  }

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
  }

  const getProjectName = (projectId: string) => {
    return projects?.find(p => p.id === projectId)?.name || '未知项目'
  }

  return (
    <div>
      <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h1 style={{ margin: 0 }}>图片管理</h1>
        <div style={{ display: 'flex', gap: 8 }}>
          <Select
            allowClear
            placeholder="筛选项目"
            style={{ width: 200 }}
            value={selectedProjectId}
            onChange={setSelectedProjectId}
            options={projects?.map((p: Project) => ({ value: p.id, label: p.name }))}
          />
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setIsUploadModalOpen(true)}>
            上传图片
          </Button>
        </div>
      </div>

      <Row gutter={[16, 16]}>
        {images?.map((image: Image) => (
          <Col key={image.id} span={6}>
            <Card
              hoverable
              cover={
                <div style={{ height: 200, overflow: 'hidden', display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#f5f5f5' }}>
                  {imageUrls[image.id] ? (
                    <img
                      src={imageUrls[image.id]}
                      alt={image.original_filename}
                      style={{ maxWidth: '100%', maxHeight: '100%', objectFit: 'contain' }}
                    />
                  ) : (
                    <span style={{ color: '#999' }}>加载中...</span>
                  )}
                </div>
              }
              actions={[
                <EyeOutlined
                  key="view"
                  onClick={() => imageUrls[image.id] && setPreviewImage(imageUrls[image.id])}
                />,
                <DeleteOutlined
                  key="delete"
                  onClick={() => handleDelete(image.id)}
                />,
              ]}
            >
              <Card.Meta
                title={image.original_filename}
                description={
                  <div>
                    <div>{image.width} × {image.height}</div>
                    <div>{formatFileSize(image.file_size)}</div>
                    <div style={{ color: '#1890ff', fontSize: 12 }}>
                      {getProjectName(image.project_id)}
                    </div>
                  </div>
                }
              />
            </Card>
          </Col>
        ))}
      </Row>

      {images?.length === 0 && !isLoading && (
        <div style={{ textAlign: 'center', padding: 48 }}>
          <p>暂无图片，点击"上传图片"添加图片</p>
        </div>
      )}

      <Modal
        open={!!previewImage}
        footer={null}
        onCancel={() => setPreviewImage(null)}
        width="80%"
        centered
      >
        {previewImage && (
          <img
            src={previewImage}
            alt="Preview"
            style={{ width: '100%', maxHeight: '80vh', objectFit: 'contain' }}
          />
        )}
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
            name="project_id"
            label="所属项目"
            rules={[{ required: true, message: '请选择项目' }]}
          >
            <Select
              placeholder="选择项目"
              options={projects?.map((p: Project) => ({ value: p.id, label: p.name }))}
            />
          </Form.Item>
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
