import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, delay, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { endSession, getSnapshot, setUser, startSession } from '../lib/session'
import { strings } from '../lib/strings.es'
import type { User } from '../types/api'
import { API, TOKEN_VALUE, errorResponse, handlers, studentUser, teacherUser } from '../tests/api'
import { expectNoSeriousA11yViolations } from '../tests/a11y'
import { server } from '../tests/server'
import { renderApp } from '../tests/utils'

const text = strings.account.deletion
const PASSWORD = 'a-typed-password-1'

interface Sent {
  count: number
  bodies: unknown[]
}

function api(
  answer: () => Response | Promise<Response> = () => new HttpResponse(null, { status: 204 }),
) {
  const sent: Sent = { count: 0, bodies: [] }
  server.use(
    http.delete(`${API}/users/me`, async ({ request }) => {
      sent.count += 1
      sent.bodies.push(await request.json())
      return answer()
    }),
    handlers.subjects([]),
    handlers.login(),
  )
  return sent
}

function open(user: User) {
  server.use(
    http.get(`${API}/users/me`, () => HttpResponse.json(user)),
    http.get(`${API}/conversations`, () => HttpResponse.json([])),
  )
  return renderApp({ route: '/account', session: { user } })
}

async function startDeletion(password: string = PASSWORD) {
  const actor = userEvent.setup()
  await actor.click(await screen.findByRole('button', { name: text.action }))
  if (password) {
    await actor.type(screen.getByLabelText(text.passwordLabel), password)
  }
  return actor
}

const confirm = () => screen.getByRole('button', { name: text.confirm })

describe('Account deletion - the confirmation', () => {
  it.each([
    ['a student', studentUser, text.bodyStudent],
    ['a teacher', teacherUser, text.bodyTeacher],
  ])('is offered to %s, says what goes and asks for the password', async (_n, user, body) => {
    api()
    open(user)
    const actor = userEvent.setup()

    await actor.click(await screen.findByRole('button', { name: text.action }))

    expect(screen.getByText(text.question)).toBeVisible()
    expect(screen.getByText(body)).toBeVisible()
    const field = screen.getByLabelText(text.passwordLabel)
    expect(field).toHaveAttribute('type', 'password')
    expect(field).toHaveAttribute('autocomplete', 'current-password')
    expect(confirm()).toBeDisabled() // nothing typed yet
  })

  it('states that it cannot be undone and that backups are not erased', () => {
    expect(text.bodyStudent).toMatch(/no se puede deshacer/i)
    expect(text.bodyStudent).toMatch(/copias de seguridad/i)
    expect(text.bodyTeacher).toMatch(/no se puede deshacer/i)
  })

  it('makes no request when the confirmation is cancelled, and forgets the typed password', async () => {
    const sent = api()
    open(studentUser)
    const actor = await startDeletion()

    await actor.click(screen.getByRole('button', { name: text.cancel }))
    await actor.click(screen.getByRole('button', { name: text.action }))

    expect(sent.count).toBe(0)
    expect(screen.getByLabelText(text.passwordLabel)).toHaveValue('')
  })

  it('does not let an empty password be sent', async () => {
    const sent = api()
    open(studentUser)
    const actor = await startDeletion('')

    await actor.click(confirm())

    expect(sent.count).toBe(0)
  })
})

describe('Account deletion - success', () => {
  it('sends the password in the body, ends the session, clears the cache and says it was deleted', async () => {
    const sent = api()
    const { currentLocation, client } = open(studentUser)
    const actor = await startDeletion()
    await screen.findByText(strings.chat.history.heading)

    await actor.click(confirm())

    await waitFor(() => expect(currentLocation()).toBe('/login'))
    expect(sent.bodies).toEqual([{ password: PASSWORD }])
    expect(getSnapshot().token).toBeNull()
    expect(client.getQueryCache().getAll()).toHaveLength(0)
    expect(await screen.findByText(strings.auth.notices.accountDeleted)).toBeVisible()
  })

  it('does not send the next sign-in to the account page of the deleted one', async () => {
    api()
    server.use(handlers.me(teacherUser), handlers.subjects([]))
    const { currentLocation } = open(studentUser)
    const actor = await startDeletion()
    await actor.click(confirm())
    await waitFor(() => expect(currentLocation()).toBe('/login'))

    await actor.type(screen.getByLabelText(strings.auth.login.email), 'next@example.com')
    await actor.type(screen.getByLabelText(strings.auth.login.password), 'another-password-1')
    await actor.click(screen.getByRole('button', { name: strings.auth.login.submit }))

    await waitFor(() => expect(currentLocation()).toBe('/subjects'))
  })

  it('keeps the typed password out of the request state once it is sent', async () => {
    api(async () => {
      await delay(60)
      return new HttpResponse(null, { status: 204 })
    })
    const { client } = open(studentUser)
    const actor = await startDeletion()

    await actor.click(confirm())

    expect(screen.getByLabelText(text.passwordLabel)).toHaveValue('')
    const stored = JSON.stringify(
      client
        .getMutationCache()
        .getAll()
        .map((m) => ({ v: m.state.variables, s: m.options.mutationKey })),
    )
    expect(stored).not.toContain(PASSWORD)
    await waitFor(() => expect(getSnapshot().token).toBeNull())
  })

  it('writes nothing to the browser storage', async () => {
    api()
    open(studentUser)
    const actor = await startDeletion()
    await actor.click(confirm())
    await waitFor(() => expect(getSnapshot().token).toBeNull())

    expect(JSON.stringify({ ...localStorage })).not.toContain(PASSWORD)
    expect(JSON.stringify({ ...sessionStorage })).not.toContain(PASSWORD)
  })
})

describe('Account deletion - refusals keep the session', () => {
  it('says the password is not correct on a 403 and asks for it again', async () => {
    const sent = api(() => errorResponse(403, 'PASSWORD_CONFIRMATION_FAILED'))
    const { currentLocation } = open(studentUser)
    const actor = await startDeletion()

    await actor.click(confirm())

    expect(await screen.findByText(text.wrongPassword)).toBeVisible()
    expect(sent.count).toBe(1)
    expect(getSnapshot().token).toBe(TOKEN_VALUE)
    expect(currentLocation()).toBe('/account')
    expect(screen.getByLabelText(text.passwordLabel)).toHaveValue('')
    expect(screen.queryByText(strings.auth.notices.accountDeleted)).not.toBeInTheDocument()
  })

  it('sends the focus back to the password field after a refusal', async () => {
    api(() => errorResponse(403, 'PASSWORD_CONFIRMATION_FAILED'))
    open(studentUser)
    const actor = await startDeletion()

    await actor.click(confirm())
    await screen.findByText(text.wrongPassword)

    await waitFor(() => expect(screen.getByLabelText(text.passwordLabel)).toHaveFocus())
  })

  it('asks to wait on a 429, with the seconds when the server gives them', async () => {
    api(() => errorResponse(429, 'RATE_LIMITED', { 'Retry-After': '42' }))
    open(studentUser)
    const actor = await startDeletion()

    await actor.click(confirm())

    expect(await screen.findByText(text.tooManyAttempts(42))).toBeVisible()
    expect(getSnapshot().token).toBe(TOKEN_VALUE)
  })

  it('tells a teacher with subjects who to ask, on a 409', async () => {
    api(() => errorResponse(409, 'CONFLICT'))
    open(teacherUser)
    const actor = await startDeletion()

    await actor.click(confirm())

    expect(await screen.findByText(text.hasSubjects)).toBeVisible()
    expect(text.hasSubjects).toMatch(/material/i)
    expect(getSnapshot().token).toBe(TOKEN_VALUE)
  })

  it('reports an error on a 500 and never says the data was removed', async () => {
    api(() => errorResponse(500, 'INTERNAL_ERROR'))
    open(studentUser)
    const actor = await startDeletion()

    await actor.click(confirm())

    expect(await screen.findByText(strings.errors.byStatus.server)).toBeVisible()
    expect(screen.queryByText(strings.auth.notices.accountDeleted)).not.toBeInTheDocument()
    expect(getSnapshot().token).toBe(TOKEN_VALUE)
  })

  it('says the outcome is unknown on a 503 and keeps the session', async () => {
    api(() => errorResponse(503, 'SERVICE_UNAVAILABLE'))
    open(studentUser)
    const actor = await startDeletion()

    await actor.click(confirm())

    expect(await screen.findByText(text.unknownOutcome)).toBeVisible()
    expect(getSnapshot().token).toBe(TOKEN_VALUE)
  })

  it('says the outcome is unknown when the network fails', async () => {
    api(() => HttpResponse.error())
    open(studentUser)
    const actor = await startDeletion()

    await actor.click(confirm())

    expect(await screen.findByText(text.unknownOutcome)).toBeVisible()
  })

  it('never shows the text the server sends', async () => {
    api(() => errorResponse(403, 'PASSWORD_CONFIRMATION_FAILED', {}, 'secret server text'))
    open(studentUser)
    const actor = await startDeletion()

    await actor.click(confirm())
    await screen.findByText(text.wrongPassword)

    expect(screen.queryByText(/secret server text/)).not.toBeInTheDocument()
  })

  it('ends the session without flashing an error on a 401', async () => {
    api(() => errorResponse(401, 'UNAUTHORIZED'))
    const { currentLocation } = open(studentUser)
    const actor = await startDeletion()

    await actor.click(confirm())

    await waitFor(() => expect(currentLocation()).toBe('/login'))
    expect(screen.queryByText(text.wrongPassword)).not.toBeInTheDocument()
  })
})

describe('Account deletion - a late answer', () => {
  it('does not end a session that started after the request was sent', async () => {
    let release: () => void = () => undefined
    const gate = new Promise<void>((resolve) => {
      release = resolve
    })
    api(async () => {
      await gate
      return new HttpResponse(null, { status: 204 })
    })
    open(studentUser)
    const actor = await startDeletion()
    await actor.click(confirm())

    endSession('signed-out')
    startSession('another-token-value', 3600)
    setUser(teacherUser)
    release()
    await delay(80)

    expect(getSnapshot().token).toBe('another-token-value')
    expect(getSnapshot().user?.id).toBe(teacherUser.id)
  })
})

describe('Account deletion - accessibility', () => {
  it('has no serious violation with the confirmation open and an error shown', async () => {
    api(() => errorResponse(403, 'PASSWORD_CONFIRMATION_FAILED'))
    const { container } = open(studentUser)
    const actor = await startDeletion()
    await actor.click(confirm())
    await screen.findByText(text.wrongPassword)

    await expectNoSeriousA11yViolations(container)
  })
})
