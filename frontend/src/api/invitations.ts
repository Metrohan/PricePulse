import { api } from './client'

export interface Invitation {
  id: string
  token: string
  role: 'admin' | 'member'
  expires_at: string
  used_at: string | null
  created_at: string
}

export const invitationsApi = {
  list: () => api.get<Invitation[]>('/admin/invitations'),
  create: (role: 'admin' | 'member' = 'member', expires_in_hours = 72) =>
    api.post<Invitation>('/admin/invitations', { role, expires_in_hours }),
}
