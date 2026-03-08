import api from './client'
import type { User } from '../types'

export interface UserListParams {
  role?: string
  status?: string
  skip?: number
  limit?: number
}

export const usersApi = {
  list: async (params: UserListParams = {}): Promise<User[]> => {
    const { role, status, skip = 0, limit = 50 } = params
    const response = await api.get<User[]>('/users', {
      params: { role, status, skip, limit }
    })
    return response.data
  },
}
