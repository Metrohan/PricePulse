import { afterEach, describe, expect, it, vi } from 'vitest'

import { api } from './client'

function response(status: number, body?: unknown): Response {
  return new Response(body === undefined ? null : JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('API token refresh', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('refreshes once after a 401 and retries the original request', async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(response(401, { detail: 'expired' }))
      .mockResolvedValueOnce(response(200, { ok: true }))
      .mockResolvedValueOnce(response(200, { id: 'user-1' }))
    vi.stubGlobal('fetch', fetchMock)

    await expect(api.get<{ id: string }>('/auth/me')).resolves.toEqual({ id: 'user-1' })
    expect(fetchMock).toHaveBeenCalledTimes(3)
    expect(fetchMock.mock.calls[1][0]).toBe('/api/auth/refresh')
    expect(fetchMock.mock.calls[2][0]).toBe('/api/auth/me')
  })

  it('does not recursively refresh a failed refresh request', async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(response(401, { detail: 'expired' }))
      .mockResolvedValueOnce(response(401, { detail: 'invalid refresh' }))
    vi.stubGlobal('fetch', fetchMock)

    await expect(api.get('/auth/me')).rejects.toMatchObject({ status: 401 })
    expect(fetchMock).toHaveBeenCalledTimes(2)
  })
})
