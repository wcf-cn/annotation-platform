import api from './client'
import type { User } from '../types'

export interface LoginRequest {
  username: string
  password: string
}

export interface RegisterRequest {
  username: string
  email: string
  password: string
  role?: string
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
}

export interface RegisterRequestRequest {
  username: string
  email: string
  password: string
  reason?: string
}

export interface RegistrationRequestResponse {
  id: string
  username: string
  email: string
  status: string
  reason?: string
  admin_note?: string
  created_at: string
  updated_at: string
  reviewed_at?: string
}

export const authApi = {
  login: async (data: LoginRequest): Promise<TokenResponse> => {
    const params = new URLSearchParams()
    params.append('username', data.username)
    params.append('password', data.password)

    const response = await api.post<TokenResponse>('/auth/login', params, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    })
    return response.data
  },

  register: async (data: RegisterRequest): Promise<User> => {
    const response = await api.post<User>('/auth/register', data)
    return response.data
  },

  registerRequest: async (data: RegisterRequestRequest): Promise<RegistrationRequestResponse> => {
    const response = await api.post<RegistrationRequestResponse>('/auth/register-request', data)
    return response.data
  },

  getRegistrationRequestStatus: async (requestId: string): Promise<RegistrationRequestResponse> => {
    const response = await api.get<RegistrationRequestResponse>(`/auth/register-request/${requestId}`)
    return response.data
  },

  refresh: async (refreshToken: string): Promise<TokenResponse> => {
    const response = await api.post<TokenResponse>('/auth/refresh', null, {
      params: { refresh_token: refreshToken },
    })
    return response.data
  },

  getMe: async (): Promise<User> => {
    const response = await api.get<User>('/auth/me')
    return response.data
  },
}
