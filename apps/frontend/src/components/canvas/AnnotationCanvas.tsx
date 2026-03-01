import { useState, useRef, useEffect, useCallback } from 'react'
import { Stage, Layer, Image as KonvaImage, Rect, Line, Circle, Transformer } from 'react-konva'
import { KonvaEventObject } from 'konva/lib/Node'
import type { Annotation, AnnotationData, BBoxData, PolygonData, KeypointData } from '../../types'

interface AnnotationCanvasProps {
  imageUrl: string
  annotations: Annotation[]
  selectedAnnotationId?: string
  onAnnotationCreate: (data: AnnotationData, type: string) => void
  onAnnotationUpdate: (id: string, data: AnnotationData) => void
  onAnnotationSelect: (id: string | undefined) => void
  tool: 'bbox' | 'polygon' | 'keypoint' | 'select'
  selectedLabel?: { id: string; color: string }
}

export default function AnnotationCanvas({
  imageUrl,
  annotations,
  selectedAnnotationId,
  onAnnotationCreate,
  onAnnotationUpdate,
  onAnnotationSelect,
  tool,
  selectedLabel,
}: AnnotationCanvasProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const stageRef = useRef<any>(null)
  const transformerRef = useRef<any>(null)
  const [image, setImage] = useState<HTMLImageElement | null>(null)
  const [stageSize, setStageSize] = useState({ width: 800, height: 600 })
  const [scale, setScale] = useState(1)

  // Drawing state
  const [isDrawing, setIsDrawing] = useState(false)
  const [drawStart, setDrawStart] = useState({ x: 0, y: 0 })
  const [currentBBox, setCurrentBBox] = useState<BBoxData | null>(null)
  const [currentPolygon, setCurrentPolygon] = useState<PolygonData | null>(null)

  // Load image
  useEffect(() => {
    const img = new window.Image()
    img.src = imageUrl
    img.onload = () => {
      setImage(img)
      // Calculate scale to fit container
      if (containerRef.current) {
        const containerWidth = containerRef.current.offsetWidth
        const containerHeight = containerRef.current.offsetHeight || 600
        const scaleX = containerWidth / img.width
        const scaleY = containerHeight / img.height
        const newScale = Math.min(scaleX, scaleY, 1)
        setScale(newScale)
        setStageSize({
          width: img.width * newScale,
          height: img.height * newScale,
        })
      }
    }
  }, [imageUrl])

  // Update transformer
  useEffect(() => {
    if (!transformerRef.current || !stageRef.current) return
    const stage = stageRef.current
    const selectedNode = stage.findOne(`#${selectedAnnotationId}`)
    if (selectedNode) {
      transformerRef.current.nodes([selectedNode])
      transformerRef.current.getLayer().batchDraw()
    } else {
      transformerRef.current.nodes([])
    }
  }, [selectedAnnotationId])

  const getPointerPosition = useCallback(() => {
    const stage = stageRef.current
    if (!stage) return { x: 0, y: 0 }
    const pos = stage.getPointerPosition()
    return {
      x: pos.x / scale,
      y: pos.y / scale,
    }
  }, [scale])

  const handleMouseDown = (e: KonvaEventObject<MouseEvent>) => {
    if (tool === 'select') return

    const pos = getPointerPosition()
    setIsDrawing(true)
    setDrawStart(pos)

    if (tool === 'polygon') {
      if (!currentPolygon) {
        setCurrentPolygon({ points: [[pos.x, pos.y]] })
      } else {
        // Check if closing the polygon
        const firstPoint = currentPolygon.points[0]
        const dist = Math.sqrt((pos.x - firstPoint[0]) ** 2 + (pos.y - firstPoint[1]) ** 2)
        if (dist < 10 && currentPolygon.points.length >= 3) {
          // Close polygon
          onAnnotationCreate(currentPolygon, 'polygon')
          setCurrentPolygon(null)
          setIsDrawing(false)
        } else {
          setCurrentPolygon({
            points: [...currentPolygon.points, [pos.x, pos.y]],
          })
        }
      }
      setIsDrawing(false)
    } else if (tool === 'keypoint') {
      const keypointData: KeypointData = { x: pos.x, y: pos.y, visibility: 2 }
      onAnnotationCreate(keypointData, 'keypoint')
      setIsDrawing(false)
    }
  }

  const handleMouseMove = (e: KonvaEventObject<MouseEvent>) => {
    if (!isDrawing || tool === 'select') return

    const pos = getPointerPosition()

    if (tool === 'bbox') {
      setCurrentBBox({
        x: Math.min(drawStart.x, pos.x),
        y: Math.min(drawStart.y, pos.y),
        width: Math.abs(pos.x - drawStart.x),
        height: Math.abs(pos.y - drawStart.y),
      })
    }
  }

  const handleMouseUp = () => {
    if (!isDrawing) return

    if (tool === 'bbox' && currentBBox && currentBBox.width > 5 && currentBBox.height > 5) {
      onAnnotationCreate(currentBBox, 'bbox')
    }

    setIsDrawing(false)
    setCurrentBBox(null)
  }

  const handleAnnotationDragEnd = (annotation: Annotation, e: KonvaEventObject<DragEvent>) => {
    const node = e.target
    if (annotation.annotation_type === 'bbox') {
      const data = annotation.data as BBoxData
      onAnnotationUpdate(annotation.id, {
        ...data,
        x: node.x() / scale,
        y: node.y() / scale,
      })
    }
  }

  const handleAnnotationTransformEnd = (annotation: Annotation, e: KonvaEventObject<Event>) => {
    const node = e.target
    if (annotation.annotation_type === 'bbox') {
      const data = annotation.data as BBoxData
      onAnnotationUpdate(annotation.id, {
        x: node.x() / scale,
        y: node.y() / scale,
        width: (node.width() * node.scaleX()) / scale,
        height: (node.height() * node.scaleY()) / scale,
      })
      node.scaleX(1)
      node.scaleY(1)
    }
  }

  const renderAnnotation = (annotation: Annotation) => {
    const isSelected = annotation.id === selectedAnnotationId
    const color = '#1890ff' // Could be derived from label
    const data = annotation.data

    switch (annotation.annotation_type) {
      case 'bbox': {
        const bbox = data as BBoxData
        return (
          <Rect
            key={annotation.id}
            id={annotation.id}
            x={bbox.x * scale}
            y={bbox.y * scale}
            width={bbox.width * scale}
            height={bbox.height * scale}
            stroke={color}
            strokeWidth={2}
            fill={`${color}20`}
            draggable={tool === 'select'}
            onClick={() => onAnnotationSelect(annotation.id)}
            onTap={() => onAnnotationSelect(annotation.id)}
            onDragEnd={(e) => handleAnnotationDragEnd(annotation, e)}
            onTransformEnd={(e) => handleAnnotationTransformEnd(annotation, e)}
          />
        )
      }
      case 'polygon': {
        const polygon = data as PolygonData
        const flatPoints = polygon.points.flat().map((p) => p * scale)
        return (
          <Line
            key={annotation.id}
            id={annotation.id}
            points={flatPoints}
            closed
            stroke={color}
            strokeWidth={2}
            fill={`${color}20`}
            draggable={tool === 'select'}
            onClick={() => onAnnotationSelect(annotation.id)}
            onTap={() => onAnnotationSelect(annotation.id)}
          />
        )
      }
      case 'keypoint': {
        const keypoint = data as KeypointData
        return (
          <Circle
            key={annotation.id}
            id={annotation.id}
            x={keypoint.x * scale}
            y={keypoint.y * scale}
            radius={6}
            fill={color}
            stroke="white"
            strokeWidth={2}
            draggable={tool === 'select'}
            onClick={() => onAnnotationSelect(annotation.id)}
            onTap={() => onAnnotationSelect(annotation.id)}
          />
        )
      }
      default:
        return null
    }
  }

  // Render current drawing
  const renderCurrentDrawing = () => {
    if (currentBBox) {
      return (
        <Rect
          x={currentBBox.x * scale}
          y={currentBBox.y * scale}
          width={currentBBox.width * scale}
          height={currentBBox.height * scale}
          stroke="#1890ff"
          strokeWidth={2}
          dash={[5, 5]}
        />
      )
    }
    if (currentPolygon) {
      const flatPoints = currentPolygon.points.flat().map((p) => p * scale)
      return (
        <>
          <Line
            points={flatPoints}
            stroke="#1890ff"
            strokeWidth={2}
            dash={[5, 5]}
          />
          {currentPolygon.points.map((point, i) => (
            <Circle
              key={i}
              x={point[0] * scale}
              y={point[1] * scale}
              radius={5}
              fill="#1890ff"
              stroke="white"
              strokeWidth={2}
            />
          ))}
        </>
      )
    }
    return null
  }

  return (
    <div
      ref={containerRef}
      style={{ width: '100%', height: '100%', overflow: 'hidden', background: '#1a1a1a' }}
      onClick={() => tool !== 'polygon' && onAnnotationSelect(undefined)}
    >
      <Stage
        ref={stageRef}
        width={stageSize.width}
        height={stageSize.height}
        scaleX={scale}
        scaleY={scale}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        style={{ cursor: tool === 'select' ? 'default' : 'crosshair' }}
      >
        <Layer>
          {image && (
            <KonvaImage
              image={image}
              width={image.width}
              height={image.height}
            />
          )}
          {annotations.map(renderAnnotation)}
          {renderCurrentDrawing()}
          {tool === 'select' && (
            <Transformer
              ref={transformerRef}
              boundBoxFunc={(oldBox, newBox) => {
                if (newBox.width < 5 || newBox.height < 5) {
                  return oldBox
                }
                return newBox
              }}
            />
          )}
        </Layer>
      </Stage>
    </div>
  )
}
