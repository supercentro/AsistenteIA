import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { getSnapshot } from '../lib/session'
import { strings } from '../lib/strings.es'
import { API, adminUser, handlers, studentUser } from '../tests/api'
import { server } from '../tests/server'
import { renderApp } from '../tests/utils'

async function clickSignOut() {
  await userEvent.click(await screen.findByRole('button', { name: strings.nav.signOut }))
}

describe('signing out revokes the token in the backend (change admin-security)', () => {
  it('calls the logout once with the current token, then clears the session', async () => {
    const calls: Array<string | null> = []
    server.use(
      http.post(`${API}/auth/logout`, ({ request }) => {
        calls.push(request.headers.get('authorization'))
        return new HttpResponse(null, { status: 204 })
      }),
    )
    const { currentLocation } = renderApp({ route: '/admin', session: { user: adminUser } })
    const token = getSnapshot().token

    await clickSignOut()

    await waitFor(() => expect(currentLocation()).toBe('/login'))
    expect(calls).toEqual([`Bearer ${token}`])
    expect(getSnapshot()).toMatchObject({ token: null, user: null })
    expect(await screen.findByRole('status')).toHaveTextContent(strings.auth.notices.signedOut)
  })

  it('clears the session when the backend answers 500', async () => {
    server.use(
      http.post(`${API}/auth/logout`, () =>
        HttpResponse.json({ code: 'INTERNAL_ERROR' }, { status: 500 }),
      ),
    )
    const { currentLocation } = renderApp({ route: '/admin', session: { user: adminUser } })

    await clickSignOut()

    await waitFor(() => expect(currentLocation()).toBe('/login'))
    expect(getSnapshot().token).toBeNull()
    expect(await screen.findByRole('status')).toHaveTextContent(strings.auth.notices.signedOut)
  })

  it('clears the session when the token was already refused (401), as a sign-out', async () => {
    server.use(
      http.post(`${API}/auth/logout`, () =>
        HttpResponse.json({ code: 'UNAUTHORIZED' }, { status: 401 }),
      ),
    )
    const { currentLocation } = renderApp({ route: '/admin', session: { user: adminUser } })

    await clickSignOut()

    await waitFor(() => expect(currentLocation()).toBe('/login'))
    expect(await screen.findByRole('status')).toHaveTextContent(strings.auth.notices.signedOut)
  })

  it('clears the session when the backend cannot be reached', async () => {
    server.use(http.post(`${API}/auth/logout`, () => HttpResponse.error()))
    const { currentLocation } = renderApp({ route: '/admin', session: { user: adminUser } })

    await clickSignOut()

    await waitFor(() => expect(currentLocation()).toBe('/login'))
    expect(getSnapshot()).toMatchObject({ token: null, user: null })
  })

  it('does the same for a student', async () => {
    let called = 0
    server.use(
      handlers.subjects([]),
      http.post(`${API}/auth/logout`, () => {
        called += 1
        return new HttpResponse(null, { status: 204 })
      }),
    )
    const { currentLocation } = renderApp({ route: '/subjects', session: { user: studentUser } })

    await clickSignOut()

    await waitFor(() => expect(currentLocation()).toBe('/login'))
    expect(called).toBe(1)
  })
})
