import { api } from './client'

export interface Channel {
  id: string
  telegram_channel_id: number
  name: string
  username: string | null
  is_active: boolean
  created_at: string
}

export const channelsApi = {
  list: () => api.get<Channel[]>('/admin/channels'),
  create: (data: { telegram_channel_id: number; name: string; username?: string }) =>
    api.post<Channel>('/admin/channels', data),
  update: (id: string, data: { name?: string; is_active?: boolean }) =>
    api.patch<Channel>(`/admin/channels/${id}`, data),
  delete: (id: string) => api.delete<void>(`/admin/channels/${id}`),
}
