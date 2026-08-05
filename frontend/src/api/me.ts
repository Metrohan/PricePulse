import { api } from './client'

export interface LinkTokenResponse {
  token: string
  deep_link: string
  expires_at: string
}

export const meApi = {
  createLinkToken: () => api.post<LinkTokenResponse>('/me/telegram/link-token'),
  unlinkTelegram: () => api.delete<void>('/me/telegram'),
}
