import api from './client'
import type { Image } from '../types'

export interface ImageListParams {
  skip?: number
  limit?: number
  project_id?: string
}

export const imagesApi = {
  list: async (params: ImageListParams = {}): Promise<Image[]> => {
    const { skip = 0, limit = 20, project_id } = params
    const response = await api.get<Image[]>('/images', {
      params: { skip, limit, project_id }
    })
    return response.data
  },

  get: async (id: string): Promise<Image> => {
    const response = await api.get<Image>(`/images/${id}`)
    return response.data
  },

  upload: async (file: File, projectId: string): Promise<Image> => {
    const formData = new FormData()
    formData.append('file', file)

    const response = await api.post<Image>('/images', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      params: { project_id: projectId },
    })
    return response.data
  },

  uploadBatch: async (files: File[], projectId: string): Promise<Image[]> => {
    const formData = new FormData()
    files.forEach((file) => formData.append('files', file))

    const response = await api.post<Image[]>('/images/batch', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      params: { project_id: projectId },
    })
    return response.data
  },

  getFileUrl: async (id: string): Promise<string> => {
    const token = localStorage.getItem('access_token')
    const response = await fetch(`/api/images/${id}/file`, {
      headers: { Authorization: `Bearer ${token}` }
    })
    if (!response.ok) {
      throw new Error('Failed to load image')
    }
    const blob = await response.blob()
    return URL.createObjectURL(blob)
  },

  getFileUrlSync: (id: string): string => {
    return `/api/images/${id}/file`
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/images/${id}`)
  },
}
