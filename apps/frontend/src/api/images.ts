import api from './client'
import type { Image } from '../types'

export const imagesApi = {
  list: async (skip = 0, limit = 20): Promise<Image[]> => {
    const response = await api.get<Image[]>('/images', { params: { skip, limit } })
    return response.data
  },

  get: async (id: string): Promise<Image> => {
    const response = await api.get<Image>(`/images/${id}`)
    return response.data
  },

  upload: async (file: File): Promise<Image> => {
    const formData = new FormData()
    formData.append('file', file)

    const response = await api.post<Image>('/images', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return response.data
  },

  uploadBatch: async (files: File[]): Promise<Image[]> => {
    const formData = new FormData()
    files.forEach((file) => formData.append('files', file))

    const response = await api.post<Image[]>('/images/batch', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return response.data
  },

  getFileUrl: (id: string): string => {
    return `/api/images/${id}/file`
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/images/${id}`)
  },
}
