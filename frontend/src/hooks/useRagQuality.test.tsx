import { QueryClientProvider } from '@tanstack/react-query'
import { renderHook, waitFor } from '@testing-library/react'
import { HttpResponse, http } from 'msw'
import type { ReactNode } from 'react'
import { beforeEach, describe, expect, it } from 'vitest'
import { createQueryClient } from '../lib/queryClient'
import { startSession } from '../lib/session'
import { API, TOKEN_VALUE } from '../tests/api'
import { comparison, DEEPEVAL_ID, LATER_ID, runDetail, runList } from '../tests/quality'
import { server } from '../tests/server'
import { useQualityComparison, useQualityRun, useQualityRuns } from './useRagQuality'

const BASE = `${API}/admin/rag-quality`

function setup() {
  const client = createQueryClient({ retryDelay: 0 })
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={client}>{children}</QueryClientProvider>
  )
  const keys = () =>
    client
      .getQueryCache()
      .findAll()
      .map((query) => query.queryKey)
  return { client, wrapper, keys }
}

describe('useRagQuality', () => {
  let requests = 0

  beforeEach(() => {
    startSession(TOKEN_VALUE, 3600)
    requests = 0
    server.use(
      http.get(`${BASE}/*`, ({ request }) => {
        requests += 1
        const path = new URL(request.url).pathname
        if (path.endsWith('/comparison')) return HttpResponse.json(comparison())
        return HttpResponse.json(path.endsWith('/runs') ? runList() : runDetail())
      }),
    )
  })

  it('keys every query by the user', async () => {
    const { wrapper, keys } = setup()

    const { result } = renderHook(
      () => [
        useQualityRuns('user-1'),
        useQualityRun('user-1', DEEPEVAL_ID),
        useQualityComparison('user-1', DEEPEVAL_ID, LATER_ID),
      ],
      { wrapper },
    )
    await waitFor(() => expect(result.current.every((query) => query.isSuccess)).toBe(true))

    expect(keys()).toEqual([
      ['rag-quality', 'user-1', 'runs'],
      ['rag-quality', 'user-1', 'run', DEEPEVAL_ID],
      ['rag-quality', 'user-1', 'comparison', DEEPEVAL_ID, LATER_ID],
    ])
  })

  it('does not ask for a run compared with itself', async () => {
    const { wrapper } = setup()

    const { result } = renderHook(() => useQualityComparison('user-1', DEEPEVAL_ID, DEEPEVAL_ID), {
      wrapper,
    })

    expect(result.current.fetchStatus).toBe('idle')
    expect(requests).toBe(0)
  })

  it('does not retry a failed read', async () => {
    server.use(
      http.get(`${BASE}/runs`, () => {
        requests += 1
        return new HttpResponse(null, { status: 500 })
      }),
    )
    const { wrapper } = setup()

    const { result } = renderHook(() => useQualityRuns('user-1'), { wrapper })
    await waitFor(() => expect(result.current.isError).toBe(true))

    expect(requests).toBe(1)
  })

  it('does not keep the results once nobody is looking at them', async () => {
    const { wrapper, keys } = setup()
    const { result, unmount } = renderHook(() => useQualityRuns('user-1'), { wrapper })
    await waitFor(() => expect(result.current.isSuccess).toBe(true))

    unmount()

    await waitFor(() => expect(keys()).toHaveLength(0))
  })
})
