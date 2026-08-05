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

  logout: () => api.post<void>('/auth/logout'),

  me: () => api.get<Me>('/auth/me'),
}
