import api from './client'
import type { Annotation, AnnotationCreate, AnnotationUpdate } from '../types'

export const annotationsApi = {
  list: async (params?: {
    image_id?: string
    task_id?: string
    annotation_type?: string
    skip?: number
    limit?: number
  }): Promise<Annotation[]> => {
    const response = await api.get<Annotation[]>('/annotations', { params })
    return response.data
  },

  get: async (id: string): Promise<Annotation> => {
    const response = await api.get<Annotation>(`/annotations/${id}`)
    return response.data
  },

  create: async (data: AnnotationCreate): Promise<Annotation> => {
    const response = await api.post<Annotation>('/annotations', data)
    return response.data
  },

  createBatch: async (data: AnnotationCreate[]): Promise<Annotation[]> => {
    const response = await api.post<Annotation[]>('/annotations/batch', data)
    return response.data
  },

  update: async (id: string, data: AnnotationUpdate): Promise<Annotation> => {
    const response = await api.put<Annotation>(`/annotations/${id}`, data)
    return response.data
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/annotations/${id}`)
  },

  review: async (id: string, status: 'approved' | 'rejected'): Promise<Annotation> => {
    const response = await api.post<Annotation>(`/annotations/${id}/review`, null, {
      params: { status },
    })
    return response.data
  },
}
