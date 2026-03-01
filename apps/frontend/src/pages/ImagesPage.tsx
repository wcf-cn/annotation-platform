import { useState, useRef } from 'react'
import { Upload, Card, Row, Col, Button, Modal, message, Image as AntImage } from 'antd'
import { PlusOutlined, DeleteOutlined, EyeOutlined } from '@ant-design/icons'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { imagesApi } from '../api/images'
import type { Image } from '../types'

export default function ImagesPage() {
  const queryClient = useQueryClient()
  const [previewImage, setPreviewImage] = useState<string | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const { data: images, isLoading } = useQuery({
    queryKey: ['images'],
    queryFn: () => imagesApi.list(0, 100),
  })

  const uploadMutation = useMutation({
    mutationFn: imagesApi.upload,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['images'] })
      message.success('Image uploaded successfully')
    },
    onError: () => message.error('Failed to upload image'),
  })

  const deleteMutation = useMutation({
    mutationFn: imagesApi.delete,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['images'] })
      message.success('Image deleted successfully')
    },
    onError: () => message.error('Failed to delete image'),
  })

  const handleUpload = async (file: File) => {
    uploadMutation.mutate(file)
    return false
  }

  const handleDelete = (id: string) => {
    Modal.confirm({
      title: 'Delete Image',
      content: 'Are you sure you want to delete this image?',
      onOk: () => deleteMutation.mutate(id),
    })
  }

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
  }

  return (
    <div>
      <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
        <h1 style={{ margin: 0 }}>Images</h1>
        <Upload
          accept="image/*"
          showUploadList={false}
          beforeUpload={handleUpload}
        >
          <Button type="primary" icon={<PlusOutlined />}>
            Upload Image
          </Button>
        </Upload>
      </div>

      <Row gutter={[16, 16]}>
        {images?.map((image: Image) => (
          <Col key={image.id} span={6}>
            <Card
              hoverable
              cover={
                <div style={{ height: 200, overflow: 'hidden', display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#f5f5f5' }}>
                  <img
                    src={imagesApi.getFileUrl(image.id)}
                    alt={image.original_filename}
                    style={{ maxWidth: '100%', maxHeight: '100%', objectFit: 'contain' }}
                  />
                </div>
              }
              actions={[
                <EyeOutlined
                  key="view"
                  onClick={() => setPreviewImage(imagesApi.getFileUrl(image.id))}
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
                  </div>
                }
              />
            </Card>
          </Col>
        ))}
      </Row>

      {images?.length === 0 && !isLoading && (
        <div style={{ textAlign: 'center', padding: 48 }}>
          <p>No images uploaded yet. Click "Upload Image" to add images.</p>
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
    </div>
  )
}
