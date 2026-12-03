import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import { matchesApi } from '../api/matches'
import MatchesPage from './MatchesPage'

vi.mock('../api/matches', () => ({
  matchesApi: { list: vi.fn() },
}))

describe('MatchesPage', () => {
  it('shows an error and retries a failed history request', async () => {
    const list = vi.mocked(matchesApi.list)
      .mockRejectedValueOnce(new Error('offline'))
      .mockResolvedValueOnce([])
    const user = userEvent.setup()

    render(<MatchesPage />)

    expect(await screen.findByText('Eşleşmeler yüklenemedi.')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Tekrar Dene' }))

    expect(await screen.findByText('Henüz eşleşme bulunamadı.')).toBeInTheDocument()
    expect(list).toHaveBeenCalledTimes(2)
  })
})
