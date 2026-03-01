import api from './client'
import type { Task, TaskCreate, TaskUpdate } from '../types'

export const tasksApi = {
  list: async (params?: {
    project_id?: string
    assignee_id?: string
    status?: string
    skip?: number
    limit?: number
  }): Promise<Task[]> => {
    const response = await api.get<Task[]>('/tasks', { params })
    return response.data
  },

  get: async (id: string): Promise<Task> => {
    const response = await api.get<Task>(`/tasks/${id}`)
    return response.data
  },

  create: async (data: TaskCreate): Promise<Task> => {
    const response = await api.post<Task>('/tasks', data)
    return response.data
  },

  update: async (id: string, data: TaskUpdate): Promise<Task> => {
    const response = await api.put<Task>(`/tasks/${id}`, data)
    return response.data
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/tasks/${id}`)
  },

  addImage: async (taskId: string, imageId: string): Promise<void> => {
    await api.post(`/tasks/${taskId}/images`, null, { params: { image_id: imageId } })
  },

  removeImage: async (taskId: string, imageId: string): Promise<void> => {
    await api.delete(`/tasks/${taskId}/images/${imageId}`)
  },
}
