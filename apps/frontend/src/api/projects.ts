import api from './client'
import type { Project, ProjectCreate, ProjectUpdate, LabelCategoryCreate } from '../types'

export const projectsApi = {
  list: async (skip = 0, limit = 20): Promise<Project[]> => {
    const response = await api.get<Project[]>('/projects', { params: { skip, limit } })
    return response.data
  },

  get: async (id: string): Promise<Project> => {
    const response = await api.get<Project>(`/projects/${id}`)
    return response.data
  },

  create: async (data: ProjectCreate): Promise<Project> => {
    const response = await api.post<Project>('/projects', data)
    return response.data
  },

  update: async (id: string, data: ProjectUpdate): Promise<Project> => {
    const response = await api.put<Project>(`/projects/${id}`, data)
    return response.data
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/projects/${id}`)
  },

  createLabelCategory: async (projectId: string, data: LabelCategoryCreate): Promise<void> => {
    await api.post(`/projects/${projectId}/labels`, data)
  },
}
