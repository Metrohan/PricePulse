import { api } from './client'

export interface Match {
  id: string
  product_id: string
  product_name: string
  channel_id: string
  channel_name: string
  telegram_message_id: number
  message_url: string
  caption: string | null
  photo_file_id: string | null
  matched_rules: Record<string, string[]>
  notified_at: string | null
  created_at: string
}

export const matchesApi = {
  list: (params?: { product_id?: string; page?: number; per_page?: number }) => {
    const qs = new URLSearchParams()
    if (params?.product_id) qs.set('product_id', params.product_id)
    if (params?.page) qs.set('page', String(params.page))
    if (params?.per_page) qs.set('per_page', String(params.per_page))
    const suffix = qs.toString() ? `?${qs}` : ''
    return api.get<Match[]>(`/matches${suffix}`)
  },
}
