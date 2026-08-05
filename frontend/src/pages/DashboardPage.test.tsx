import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { matchesApi } from '../api/matches'
import { productsApi } from '../api/products'
import DashboardPage from './DashboardPage'

vi.mock('../api/products', () => ({
  productsApi: { list: vi.fn() },
}))
vi.mock('../api/matches', () => ({
  matchesApi: { list: vi.fn() },
}))

describe('DashboardPage', () => {
  it('shows product and recent match counts', async () => {
    vi.mocked(productsApi.list).mockResolvedValue([
      { id: 'p1', name: 'Phone', is_active: true, created_at: '', updated_at: '' },
      { id: 'p2', name: 'Laptop', is_active: true, created_at: '', updated_at: '' },
    ])
    vi.mocked(matchesApi.list).mockResolvedValue([
      {
        id: 'm1', product_id: 'p1', product_name: 'Phone', channel_id: 'c1',
        channel_name: 'Deals', telegram_message_id: 1, message_url: '#', caption: null,
        photo_file_id: null, matched_rules: {}, notified_at: null, created_at: '',
      },
    ])

    render(<DashboardPage />)

    expect(await screen.findByText('2')).toBeInTheDocument()
    expect(screen.getByText('1')).toBeInTheDocument()
  })
})
