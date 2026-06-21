import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

export interface LoginRequest {
  email: string
  password: string
}

export interface RegisterRequest {
  email: string
  password: string
  confirm_password: string
  code: string
}

export interface User {
  id: number
  email: string
}

export interface LoginResponse {
  user: User
  token: string
}

export interface SendCodeResponse {
  code?: string
}

export const authApi = {
  sendCode: async (email: string): Promise<void> => {
    await api.get('/auth/code', { params: { email } })
  },

  register: async (data: RegisterRequest): Promise<void> => {
    await api.post('/auth/register', data)
  },

  login: async (data: LoginRequest): Promise<LoginResponse> => {
    const response = await api.post<LoginResponse>('/auth/login', data)
    return response.data
  }
}

export default api