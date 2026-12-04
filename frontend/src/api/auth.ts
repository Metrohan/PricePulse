import { api } from './client'

export interface Me {
  id: string
  username: string
  email: string
  role: 'admin' | 'member'
  telegram_chat_id: number | null
}

export const authApi = {
  login: (username: string, password: string) =>
    api.post<Me>('/auth/login', { username, password }),

  register: (data: { invite_token: string; email: string; username: string; password: string }) =>
    api.post<Me>('/auth/register', data),

  changePassword: (current_password: string, new_password: string) =>
    api.post<{ message: string }>('/auth/change-password', { current_password, new_password }),

  logout: () => api.post<void>('/auth/logout'),

  me: () => api.get<Me>('/auth/me'),
}
