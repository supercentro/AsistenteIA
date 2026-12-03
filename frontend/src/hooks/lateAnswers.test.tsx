import { QueryClientProvider } from '@tanstack/react-query'
import { act, renderHook } from '@testing-library/react'
import { HttpResponse, delay, http } from 'msw'
import type { ReactNode } from 'react'
import { describe, expect, it } from 'vitest'
import { createQueryClient } from '../lib/queryClient'
import { setUser, startSession } from '../lib/session'
import { API, TOKEN_VALUE, studentUser } from '../tests/api'
import { preferencesOf } from '../tests/preferences'
import { server } from '../tests/server'
import { useDeleteAllPreferences } from './useDeleteAllPreferences'
import { preferencesKey } from './usePreferences'
import { useRemovePreferences } from './useRemovePreferences'

const SUBJECT = '33333333-3333-4333-8333-333333333333'
const stored = preferencesOf(SUBJECT, { answer_length: 'brief', explanation_style: null })

function setup() {
  startSession(TOKEN_VALUE, 3600)
  setUser(studentUser)
  const client = createQueryClient()
  client.setQueryData(preferencesKey(studentUser.id, SUBJECT), stored)
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={client}>{children}</QueryClientProvider>
  )
  return { client, wrapper }
}

describe('A late answer of a previous session', () => {
  it('does not empty the cache after a removal sent by another session', async () => {
    const { client, wrapper } = setup()
    server.use(
      http.delete(`${API}/subjects/${SUBJECT}/preferences`, async () => {
        await delay(60)
        return new HttpResponse(null, { status: 204 })
      }),
    )
    const { result } = renderHook(() => useRemovePreferences(studentUser.id, SUBJECT), { wrapper })

    let pending: Promise<unknown> = Promise.resolve()
    act(() => {
      pending = result.current.mutateAsync()
    })
    startSession(`${TOKEN_VALUE}-other`, 3600)
    await act(async () => {
      await pending.catch(() => undefined)
    })

    expect(client.getQueryData(preferencesKey(studentUser.id, SUBJECT))).toEqual(stored)
  })

  it('does not drop the cache after a deletion of everything sent by another session', async () => {
    const { client, wrapper } = setup()
    server.use(
      http.delete(`${API}/users/me/preferences`, async () => {
        await delay(60)
        return new HttpResponse(null, { status: 204 })
      }),
    )
    const { result } = renderHook(() => useDeleteAllPreferences(studentUser.id), { wrapper })

    let pending: Promise<unknown> = Promise.resolve()
    act(() => {
      pending = result.current.mutateAsync()
    })
    startSession(`${TOKEN_VALUE}-other`, 3600)
    await act(async () => {
      await pending.catch(() => undefined)
    })

    expect(client.getQueryData(preferencesKey(studentUser.id, SUBJECT))).toEqual(stored)
  })

  it('drops the cache of the same session after a deletion of everything', async () => {
    const { client, wrapper } = setup()
    server.use(
      http.delete(`${API}/users/me/preferences`, () => new HttpResponse(null, { status: 204 })),
    )
    const { result } = renderHook(() => useDeleteAllPreferences(studentUser.id), { wrapper })

    await act(async () => {
      await result.current.mutateAsync()
    })

    expect(client.getQueryData(preferencesKey(studentUser.id, SUBJECT))).toBeUndefined()
  })
})
