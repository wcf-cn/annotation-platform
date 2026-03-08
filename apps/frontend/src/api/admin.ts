import api from './client'

export interface RegistrationRequestItem {
  id: string
  username: string
  email: string
  status: string
  reason?: string
  created_at: string
}

export interface AdminApi {
  getRegistrationRequests: (status?: string) => Promise<RegistrationRequestItem[]>
  approveRegistrationRequest: (id: string, adminNote?: string) => Promise<void>
  rejectRegistrationRequest: (id: string, adminNote?: string) => Promise<void>
}

export const adminApi: AdminApi = {
  getRegistrationRequests: async (status: string = 'pending'): Promise<RegistrationRequestItem[]> => {
    const response = await api.get<RegistrationRequestItem[]>('/admin/registration-requests', {
      params: { status_filter: status },
    })
    return response.data
  },

  approveRegistrationRequest: async (id: string, adminNote?: string): Promise<void> => {
    await api.post(`/admin/registration-requests/${id}/approve`, { admin_note: adminNote })
  },

  rejectRegistrationRequest: async (id: string, adminNote?: string): Promise<void> => {
    await api.post(`/admin/registration-requests/${id}/reject`, { admin_note: adminNote })
  },
}
