export interface User {
  id: string
  username: string
  email: string
  role: string
  team_id?: string
  status: string
  created_at: string
}

export interface Team {
  id: string
  name: string
  leader_id?: string
  created_at: string
}

export interface Project {
  id: string
  name: string
  description?: string
  annotation_types: string[]
  label_schema: Record<string, unknown>
  creator_id: string
  status: string
  created_at: string
  updated_at: string
  label_categories?: LabelCategory[]
  stats?: ProjectStats
}

export interface ProjectStats {
  task_count: number
  image_count: number
  annotation_count: number
  pending_review_count: number
}

export interface ProjectCreate {
  name: string
  description?: string
  annotation_types: string[]
  label_schema: Record<string, unknown>
}

export interface ProjectUpdate {
  name?: string
  description?: string
  annotation_types?: string[]
  label_schema?: Record<string, unknown>
  status?: string
}

export interface LabelCategory {
  id: string
  project_id: string
  name: string
  type: string
  color: string
  created_at: string
}

export interface LabelCategoryCreate {
  name: string
  type: string
  color?: string
  labels?: LabelCreate[]
}

export interface LabelCreate {
  name: string
  color?: string
  attributes?: Record<string, unknown>
}

export interface Task {
  id: string
  project_id: string
  name: string
  description?: string
  assignee_id?: string
  reviewer_id?: string
  status: string
  priority: number
  due_date?: string
  metadata?: Record<string, unknown>
  created_at: string
  updated_at: string
  task_images?: TaskImage[]
}

export interface TaskCreate {
  name: string
  description?: string
  project_id: string
  assignee_id?: string
  reviewer_id?: string
  priority?: number
  due_date?: string
  metadata?: Record<string, unknown>
  image_ids?: string[]
}

export interface TaskUpdate {
  name?: string
  description?: string
  assignee_id?: string
  reviewer_id?: string
  status?: string
  priority?: number
  due_date?: string
  metadata?: Record<string, unknown>
}

export interface TaskImage {
  id: string
  task_id: string
  image_id: string
  order: number
  status: string
  created_at: string
  image?: Image
}

export interface Image {
  id: string
  filename: string
  original_filename: string
  file_size: number
  width: number
  height: number
  format: string
  project_id: string
  uploaded_by?: string
  created_at: string
  extra_data?: Record<string, unknown>
}

export interface Annotation {
  id: string
  image_id: string
  task_id?: string
  label_id?: string
  annotator_id?: string
  annotation_type: 'bbox' | 'polygon' | 'keypoint' | 'classification'
  data: AnnotationData
  confidence?: number
  attributes?: Record<string, unknown>
  metadata?: Record<string, unknown>
  is_reviewed: boolean
  reviewed_by?: string
  reviewed_at?: string
  review_status?: 'approved' | 'rejected'
  parent_id?: string
  created_at: string
  updated_at: string
}

export interface AnnotationCreate {
  image_id: string
  annotation_type: 'bbox' | 'polygon' | 'keypoint' | 'classification'
  data: AnnotationData
  task_id?: string
  label_id?: string
  attributes?: Record<string, unknown>
  confidence?: number
  parent_id?: string
}

export interface AnnotationUpdate {
  data?: AnnotationData
  label_id?: string
  attributes?: Record<string, unknown>
  is_reviewed?: boolean
  review_status?: 'approved' | 'rejected'
}

export type AnnotationData = BBoxData | PolygonData | KeypointData | ClassificationData

export interface BBoxData {
  x: number
  y: number
  width: number
  height: number
}

export interface PolygonData {
  points: number[][]
}

export interface KeypointData {
  x: number
  y: number
  visibility: number
}

export interface ClassificationData {
  value: string
}
