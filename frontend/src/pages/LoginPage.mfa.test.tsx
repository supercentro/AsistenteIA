import { act, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { getSnapshot } from '../lib/session'
import { strings } from '../lib/strings.es'
import { expectNoSeriousA11yViolations } from '../tests/a11y'
import {
  API,
  TOKEN_VALUE,
  adminUser,
  errorResponse,
  handlers,
  studentUser,
  tokenResponse,
} from '../tests/api'
import { server } from '../tests/server'
import { renderApp } from '../tests/utils'

const PASSWORD = 'a-very-long-password'
const CHALLENGE = 'challenge-value-not-a-token'
const CODE = '123456'

function challengeHandler(expiresIn = 300) {
  return http.post(`${API}/auth/login`, () =>
    HttpResponse.json({ mfa_required: true, challenge: CHALLENGE, expires_in: expiresIn }),
  )
}

async function firstStep(email = 'admin@example.com') {
  const user = userEvent.setup()
  await user.type(await screen.findByLabelText(strings.auth.login.email), email)
  await user.type(screen.getByLabelText(strings.auth.login.password), PASSWORD)
  await user.click(screen.getByRole('button', { name: strings.auth.login.submit }))
  return user
}

async function typeCode(user: ReturnType<typeof userEvent.setup>, code: string) {
  await user.type(await screen.findByLabelText(strings.auth.mfa.code), code)
  await user.click(screen.getByRole('button', { name: strings.auth.mfa.submit }))
}

afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
})

describe('LoginPage - the second step of an administrator', () => {
  it('asks for the code after the password and starts the session only after the code', async () => {
    let verified: unknown
    server.use(
      challengeHandler(),
      http.post(`${API}/auth/mfa/verify`, async ({ request }) => {
        verified = await request.json()
        return HttpResponse.json(tokenResponse(900))
      }),
      handlers.me(adminUser),
    )
    const { currentLocation } = renderApp({ route: '/login' })

    const user = await firstStep()

    expect(await screen.findByRole('heading', { name: strings.auth.mfa.title })).toBeInTheDocument()
    expect(getSnapshot()).toMatchObject({ token: null, user: null }) // the challenge is no session
    await typeCode(user, CODE)

    await waitFor(() => expect(currentLocation()).toBe('/admin'))
    expect(verified).toEqual({ challenge: CHALLENGE, code: CODE })
    expect(getSnapshot().user?.role).toBe('admin')
    expect(getSnapshot().token).toBe(TOKEN_VALUE)
  })

  it('shows one generic error for a wrong code and clears the field, with no token', async () => {
    server.use(
      challengeHandler(),
      http.post(`${API}/auth/mfa/verify`, () =>
        errorResponse(401, 'INVALID_CREDENTIALS', {}, 'code 123456 was already used'),
      ),
    )
    renderApp({ route: '/login' })
    const user = await firstStep()

    await typeCode(user, CODE)

    expect(await screen.findByRole('alert')).toHaveTextContent(strings.auth.errors.invalidCode)
    expect(screen.getByLabelText(strings.auth.mfa.code)).toHaveValue('')
    expect(getSnapshot()).toMatchObject({ token: null, user: null })
    expect(document.body).not.toHaveTextContent('already used')
  })

  it('accepts a code pasted with a space, sending only the digits', async () => {
    let verified: { code?: string } = {}
    server.use(
      challengeHandler(),
      http.post(`${API}/auth/mfa/verify`, async ({ request }) => {
        verified = (await request.json()) as { code?: string }
        return errorResponse(401, 'INVALID_CREDENTIALS')
      }),
    )
    renderApp({ route: '/login' })
    const user = await firstStep()

    await typeCode(user, '123 456')

    await waitFor(() => expect(verified.code).toBe('123456'))
  })

  it('keeps no password or challenge in the login mutation once the code is asked', async () => {
    server.use(challengeHandler())
    renderApp({ route: '/login' })
    await firstStep()

    expect(await screen.findByLabelText(strings.auth.mfa.code)).toBeInTheDocument()
    expect(document.body).not.toHaveTextContent(PASSWORD)
  })

  it('does not call the server for a code that is not six digits', async () => {
    let calls = 0
    server.use(
      challengeHandler(),
      http.post(`${API}/auth/mfa/verify`, () => {
        calls += 1
        return HttpResponse.json(tokenResponse())
      }),
    )
    renderApp({ route: '/login' })
    const user = await firstStep()

    await typeCode(user, '12a')

    expect(await screen.findByText(strings.auth.validation.codeFormat)).toBeInTheDocument()
    expect(calls).toBe(0)
  })

  it('goes back to the first screen after the limit of wrong codes, discarding the challenge', async () => {
    server.use(
      challengeHandler(),
      http.post(`${API}/auth/mfa/verify`, () => errorResponse(401, 'INVALID_CREDENTIALS')),
    )
    renderApp({ route: '/login' })
    const user = await firstStep()

    for (let attempt = 0; attempt < 4; attempt += 1) {
      await typeCode(user, CODE)
      await screen.findByRole('alert') // still on the code screen after each of the first four
      expect(screen.getByLabelText(strings.auth.mfa.code)).toHaveValue('')
    }
    await typeCode(user, CODE) // the fifth wrong code discards the challenge

    expect(
      await screen.findByRole('button', { name: strings.auth.login.submit }),
    ).toBeInTheDocument()
    expect(screen.getByLabelText(strings.auth.login.password)).toHaveValue('') // not kept
  })

  it('goes back on request and does not keep the password', async () => {
    server.use(challengeHandler())
    renderApp({ route: '/login' })
    const user = await firstStep()

    await user.click(await screen.findByRole('button', { name: strings.auth.mfa.back }))

    expect(await screen.findByLabelText(strings.auth.login.password)).toHaveValue('')
    expect(screen.queryByLabelText(strings.auth.mfa.code)).not.toBeInTheDocument()
  })

  it('returns to the first screen with a notice when the challenge expires', async () => {
    server.use(challengeHandler(1))
    renderApp({ route: '/login' })
    await firstStep()
    await screen.findByLabelText(strings.auth.mfa.code)

    await waitFor(
      () => expect(screen.getByRole('status')).toHaveTextContent(strings.auth.notices.mfaExpired),
      { timeout: 3000 },
    )
    expect(screen.getByLabelText(strings.auth.login.email)).toBeInTheDocument()
  })

  it('keeps no challenge, code or password in any browser storage, cookie or the address', async () => {
    server.use(challengeHandler(), handlers.me(adminUser))
    server.use(http.post(`${API}/auth/mfa/verify`, () => HttpResponse.json(tokenResponse())))
    const { currentLocation } = renderApp({ route: '/login' })
    const user = await firstStep()
    await typeCode(user, CODE)
    await waitFor(() => expect(currentLocation()).toBe('/admin'))

    const kept = [
      JSON.stringify({ ...window.localStorage }),
      JSON.stringify({ ...window.sessionStorage }),
      document.cookie,
      window.location.href,
    ].join(' ')
    expect(kept).not.toContain(CHALLENGE)
    expect(kept).not.toContain(CODE)
    expect(kept).not.toContain(PASSWORD)
  })

  it('shows no extra step to a student', async () => {
    server.use(handlers.login(), handlers.me(studentUser), handlers.subjects([]))
    const { currentLocation } = renderApp({ route: '/login' })

    await firstStep('ana@example.com')

    await waitFor(() => expect(currentLocation()).toBe('/subjects'))
    expect(screen.queryByLabelText(strings.auth.mfa.code)).not.toBeInTheDocument()
  })

  it('has no serious accessibility violations and labels the code field', async () => {
    server.use(challengeHandler())
    const { container } = renderApp({ route: '/login' })
    await firstStep()

    const field = await screen.findByLabelText(strings.auth.mfa.code)

    expect(field).toHaveAttribute('autocomplete', 'one-time-code')
    expect(field).toHaveAttribute('inputmode', 'numeric')
    await act(async () => undefined)
    await expectNoSeriousA11yViolations(container)
  })
})
