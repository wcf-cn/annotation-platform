import { Button, Space, Select, Tooltip, Divider } from 'antd'
import {
  SelectOutlined,
  BorderOutlined,
  DrawSquareOutlined,
  AimOutlined,
  DeleteOutlined,
  UndoOutlined,
  RedoOutlined,
  ZoomInOutlined,
  ZoomOutOutlined,
} from '@ant-design/icons'

interface AnnotationToolbarProps {
  tool: 'select' | 'bbox' | 'polygon' | 'keypoint'
  onToolChange: (tool: 'select' | 'bbox' | 'polygon' | 'keypoint') => void
  labels?: { id: string; name: string; color: string }[]
  selectedLabel?: string
  onLabelChange: (labelId: string) => void
  onUndo?: () => void
  onRedo?: () => void
  onDelete?: () => void
  canUndo?: boolean
  canRedo?: boolean
  canDelete?: boolean
  zoom?: number
  onZoomIn?: () => void
  onZoomOut?: () => void
}

export default function AnnotationToolbar({
  tool,
  onToolChange,
  labels,
  selectedLabel,
  onLabelChange,
  onUndo,
  onRedo,
  onDelete,
  canUndo = false,
  canRedo = false,
  canDelete = false,
  zoom = 100,
  onZoomIn,
  onZoomOut,
}: AnnotationToolbarProps) {
  const tools = [
    { key: 'select', icon: <SelectOutlined />, label: 'Select (V)' },
    { key: 'bbox', icon: <BorderOutlined />, label: 'Bounding Box (B)' },
    { key: 'polygon', icon: <DrawSquareOutlined />, label: 'Polygon (P)' },
    { key: 'keypoint', icon: <AimOutlined />, label: 'Keypoint (K)' },
  ]

  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        padding: '8px 16px',
        background: '#fff',
        borderBottom: '1px solid #f0f0f0',
        gap: 16,
      }}
    >
      {/* Tools */}
      <Space>
        {tools.map((t) => (
          <Tooltip key={t.key} title={t.label}>
            <Button
              type={tool === t.key ? 'primary' : 'default'}
              icon={t.icon}
              onClick={() => onToolChange(t.key as any)}
            />
          </Tooltip>
        ))}
      </Space>

      <Divider type="vertical" style={{ height: 24 }} />

      {/* Labels */}
      {labels && labels.length > 0 && (
        <>
          <Select
            style={{ width: 150 }}
            placeholder="Select label"
            value={selectedLabel}
            onChange={onLabelChange}
            options={labels.map((l) => ({
              value: l.id,
              label: (
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <div
                    style={{
                      width: 12,
                      height: 12,
                      background: l.color,
                      borderRadius: 2,
                    }}
                  />
                  {l.name}
                </div>
              ),
            }))}
          />
          <Divider type="vertical" style={{ height: 24 }} />
        </>
      )}

      {/* Actions */}
      <Space>
        <Tooltip title="Undo (Ctrl+Z)">
          <Button
            icon={<UndoOutlined />}
            onClick={onUndo}
            disabled={!canUndo}
          />
        </Tooltip>
        <Tooltip title="Redo (Ctrl+Y)">
          <Button
            icon={<RedoOutlined />}
            onClick={onRedo}
            disabled={!canRedo}
          />
        </Tooltip>
        <Tooltip title="Delete (Del)">
          <Button
            icon={<DeleteOutlined />}
            onClick={onDelete}
            disabled={!canDelete}
            danger
          />
        </Tooltip>
      </Space>

      <Divider type="vertical" style={{ height: 24 }} />

      {/* Zoom */}
      <Space>
        <Button icon={<ZoomOutOutlined />} onClick={onZoomOut} />
        <span style={{ width: 50, textAlign: 'center' }}>{Math.round(zoom)}%</span>
        <Button icon={<ZoomInOutlined />} onClick={onZoomIn} />
      </Space>
    </div>
  )
}
