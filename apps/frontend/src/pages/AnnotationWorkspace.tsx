import { useState, useEffect, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Card, Row, Col, Button, message, Spin, Typography } from 'antd'
import { ArrowLeftOutlined, SaveOutlined } from '@ant-design/icons'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import AnnotationCanvas from '../components/canvas/AnnotationCanvas'
import AnnotationToolbar from '../components/canvas/AnnotationToolbar'
import AnnotationList from '../components/canvas/AnnotationList'
import { tasksApi } from '../api/tasks'
import { imagesApi } from '../api/images'
import { annotationsApi } from '../api/annotations'
import { projectsApi } from '../api/projects'
import type { Annotation, AnnotationData, Task, Image, LabelCategory } from '../types'

const { Title } = Typography

export default function AnnotationWorkspace() {
  const { taskId } = useParams<{ taskId: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const [tool, setTool] = useState<'select' | 'bbox' | 'polygon' | 'keypoint'>('bbox')
  const [selectedLabel, setSelectedLabel] = useState<string>()
  const [selectedAnnotationId, setSelectedAnnotationId] = useState<string>()
  const [currentImageIndex, setCurrentImageIndex] = useState(0)
  const [pendingChanges, setPendingChanges] = useState(false)

  // Fetch task data
  const { data: task, isLoading: taskLoading } = useQuery({
    queryKey: ['task', taskId],
    queryFn: () => tasksApi.get(taskId!),
    enabled: !!taskId,
  })

  // Fetch project for labels
  const { data: project } = useQuery({
    queryKey: ['project', task?.project_id],
    queryFn: () => projectsApi.get(task!.project_id),
    enabled: !!task?.project_id,
  })

  // Get current image
  const currentTaskImage = task?.task_images?.[currentImageIndex]
  const currentImage = currentTaskImage?.image
  const taskImageId = currentTaskImage?.id

  // Fetch annotations for current image
  const { data: annotations, isLoading: annotationsLoading } = useQuery({
    queryKey: ['annotations', currentImage?.id],
    queryFn: () => annotationsApi.list({ image_id: currentImage!.id }),
    enabled: !!currentImage?.id,
  })

  // Mutations
  const createAnnotationMutation = useMutation({
    mutationFn: annotationsApi.create,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['annotations', currentImage?.id] })
      setPendingChanges(false)
    },
  })

  const updateAnnotationMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: AnnotationData }) =>
      annotationsApi.update(id, { data }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['annotations', currentImage?.id] })
    },
  })

  const deleteAnnotationMutation = useMutation({
    mutationFn: annotationsApi.delete,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['annotations', currentImage?.id] })
      setSelectedAnnotationId(undefined)
    },
  })

  const reviewAnnotationMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: 'approved' | 'rejected' }) =>
      annotationsApi.review(id, status),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['annotations', currentImage?.id] })
    },
  })

  // Handlers
  const handleAnnotationCreate = useCallback(
    (data: AnnotationData, type: string) => {
      if (!currentImage?.id || !task?.project_id) return

      createAnnotationMutation.mutate({
        image_id: currentImage.id,
        task_id: taskId,
        annotation_type: type as any,
        data,
        label_id: selectedLabel,
      })
    },
    [currentImage?.id, task?.project_id, taskId, selectedLabel, createAnnotationMutation]
  )

  const handleAnnotationUpdate = useCallback(
    (id: string, data: AnnotationData) => {
      updateAnnotationMutation.mutate({ id, data })
    },
    [updateAnnotationMutation]
  )

  const handleAnnotationDelete = useCallback(
    (id: string) => {
      deleteAnnotationMutation.mutate(id)
    },
    [deleteAnnotationMutation]
  )

  const handleAnnotationReview = useCallback(
    (id: string, status: 'approved' | 'rejected') => {
      reviewAnnotationMutation.mutate({ id, status })
    },
    [reviewAnnotationMutation]
  )

  // Keyboard shortcuts
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return

      switch (e.key.toLowerCase()) {
        case 'v':
          setTool('select')
          break
        case 'b':
          setTool('bbox')
          break
        case 'p':
          setTool('polygon')
          break
        case 'k':
          setTool('keypoint')
          break
        case 'delete':
        case 'backspace':
          if (selectedAnnotationId) {
            handleAnnotationDelete(selectedAnnotationId)
          }
          break
        case 'arrowleft':
          if (currentImageIndex > 0) {
            setCurrentImageIndex(currentImageIndex - 1)
          }
          break
        case 'arrowright':
          if (task?.task_images && currentImageIndex < task.task_images.length - 1) {
            setCurrentImageIndex(currentImageIndex + 1)
          }
          break
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [selectedAnnotationId, currentImageIndex, task?.task_images, handleAnnotationDelete])

  // Get labels from project - LabelCategory doesn't have labels array, we use label_schema
  const labels = project?.label_categories?.flatMap((cat: LabelCategory) => {
    // Labels are stored in project's label_schema, not in LabelCategory
    const categoryLabels = (project.label_schema?.categories as any[])?.find(
      (c: any) => c.name === cat.name
    )?.labels || []
    return categoryLabels.map((l: any) => ({
      id: l.id || l.name,
      name: l.name,
      color: l.color || cat.color,
    }))
  }) || []

  if (taskLoading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh' }}>
        <Spin size="large" />
      </div>
    )
  }

  if (!task) {
    return <div>Task not found</div>
  }

  return (
    <div style={{ height: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          padding: '12px 16px',
          background: '#fff',
          borderBottom: '1px solid #f0f0f0',
        }}
      >
        <Button icon={<ArrowLeftOutlined />} onClick={() => navigate(-1)} style={{ marginRight: 16 }}>
          Back
        </Button>
        <Title level={4} style={{ margin: 0, flex: 1 }}>
          {task.name}
        </Title>
        <span>
          Image {currentImageIndex + 1} of {task.task_images?.length || 0}
        </span>
      </div>

      {/* Toolbar */}
      <AnnotationToolbar
        tool={tool}
        onToolChange={setTool}
        labels={labels}
        selectedLabel={selectedLabel}
        onLabelChange={setSelectedLabel}
        canDelete={!!selectedAnnotationId}
        onDelete={() => selectedAnnotationId && handleAnnotationDelete(selectedAnnotationId)}
      />

      {/* Main content */}
      <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
        {/* Canvas */}
        <div style={{ flex: 1, position: 'relative' }}>
          {currentImage ? (
            <AnnotationCanvas
              imageUrl={imagesApi.getFileUrlSync(currentImage.id)}
              annotations={annotations || []}
              selectedAnnotationId={selectedAnnotationId}
              onAnnotationCreate={handleAnnotationCreate}
              onAnnotationUpdate={handleAnnotationUpdate}
              onAnnotationSelect={setSelectedAnnotationId}
              tool={tool}
              selectedLabel={labels.find((l: any) => l.id === selectedLabel)}
            />
          ) : (
            <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%' }}>
              <p>No images in this task</p>
            </div>
          )}
        </div>

        {/* Sidebar */}
        <div
          style={{
            width: 300,
            background: '#fff',
            borderLeft: '1px solid #f0f0f0',
            display: 'flex',
            flexDirection: 'column',
          }}
        >
          {/* Image thumbnails */}
          <div
            style={{
              padding: 12,
              borderBottom: '1px solid #f0f0f0',
              maxHeight: 150,
              overflowX: 'auto',
            }}
          >
            <div style={{ display: 'flex', gap: 8 }}>
              {task.task_images?.map((ti: any, index: number) => (
                <div
                  key={ti.id}
                  onClick={() => setCurrentImageIndex(index)}
                  style={{
                    width: 60,
                    height: 60,
                    border: index === currentImageIndex ? '2px solid #1890ff' : '1px solid #d9d9d9',
                    borderRadius: 4,
                    cursor: 'pointer',
                    overflow: 'hidden',
                    flexShrink: 0,
                  }}
                >
                  <img
                    src={imagesApi.getFileUrlSync(ti.image.id)}
                    alt=""
                    style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                  />
                </div>
              ))}
            </div>
          </div>

          {/* Annotations list */}
          <div style={{ flex: 1, overflow: 'auto', padding: 12 }}>
            <h4 style={{ marginBottom: 12 }}>Annotations ({annotations?.length || 0})</h4>
            <AnnotationList
              annotations={annotations || []}
              selectedId={selectedAnnotationId}
              onSelect={setSelectedAnnotationId}
              onDelete={handleAnnotationDelete}
              onReview={handleAnnotationReview}
            />
          </div>
        </div>
      </div>
    </div>
  )
}
