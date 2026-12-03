import { act, fireEvent, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { strings } from '../lib/strings.es'
import { expectNoSeriousA11yViolations } from '../tests/a11y'
import {
  API,
  errorResponse,
  handlers,
  studentUser,
  teacherUser,
  unconsentedStudent,
} from '../tests/api'
import { PREFERENCES_SWITCH } from '../tests/preferences'
import { server } from '../tests/server'
import { renderApp } from '../tests/utils'
import type { User } from '../types/api'

const text = strings.account.preferences

afterEach(() => {
  vi.unstubAllEnvs()
})

interface Requests {
  all: number
  others: string[]
}

function api(
  answer: () => Response = () => new HttpResponse(null, { status: 204 }),
  profile: User = studentUser,
): Requests {
  const requests: Requests = { all: 0, others: [] }
  server.use(
    http.delete(`${API}/users/me/preferences`, () => {
      requests.all += 1
      return answer()
    }),
    handlers.subjects([]),
    handlers.me(profile),
  )
  server.events.on('request:start', ({ request }) => {
    if (request.url.includes('/preferences') && !request.url.endsWith('/users/me/preferences')) {
      requests.others.push(`${request.method} ${request.url}`)
    }
  })
  return requests
}

function open(user: User) {
  return renderApp({ route: '/account', session: { user } })
}

async function confirm() {
  const actor = userEvent.setup()
  await actor.click(await screen.findByRole('button', { name: text.action }))
  await actor.click(screen.getByRole('button', { name: text.confirm }))
  return actor
}

afterEach(() => {
  server.events.removeAllListeners()
})

describe.each([
  ['off', 'false'],
  ['on', 'true'],
])('Account page - delete all preferences, interface switch %s (decision Q11)', (_name, value) => {
  it('offers the action to a student, asks first and sends one delete on confirmation', async () => {
    vi.stubEnv(PREFERENCES_SWITCH, value)
    const requests = api()
    open(studentUser)

    await confirm()

    expect(await screen.findByText(text.done)).toBeVisible()
    expect(requests.all).toBe(1)
  })

  it('sends nothing when the student cancels', async () => {
    vi.stubEnv(PREFERENCES_SWITCH, value)
    const requests = api()
    open(studentUser)
    const actor = userEvent.setup()

    await actor.click(await screen.findByRole('button', { name: text.action }))
    expect(screen.getByText(text.question)).toBeVisible()
    await actor.click(screen.getByRole('button', { name: text.cancel }))

    expect(requests.all).toBe(0)
    expect(screen.getByRole('button', { name: text.action })).toHaveFocus()
  })

  it('offers it also to a student held at the consent screen', async () => {
    vi.stubEnv(PREFERENCES_SWITCH, value)
    const requests = api(undefined, unconsentedStudent)
    open(unconsentedStudent)

    await confirm()

    expect(await screen.findByText(text.done)).toBeVisible()
    expect(requests.all).toBe(1)
  })

  it('does not show it to a teacher', async () => {
    vi.stubEnv(PREFERENCES_SWITCH, value)
    api(undefined, teacherUser)
    open(teacherUser)

    await screen.findByRole('heading', { name: strings.account.title })

    expect(screen.queryByRole('button', { name: text.action })).not.toBeInTheDocument()
  })
})

describe('Account page - delete all preferences with the switch off', () => {
  it('never reads or replaces preferences', async () => {
    vi.stubEnv(PREFERENCES_SWITCH, 'false')
    const requests = api()
    open(studentUser)

    await confirm()
    await screen.findByText(text.done)

    expect(requests.others).toEqual([])
  })

  it('has no serious accessibility violation, closed and open', async () => {
    vi.stubEnv(PREFERENCES_SWITCH, 'false')
    api()
    const { container } = open(studentUser)
    const actor = userEvent.setup()
    await screen.findByRole('button', { name: text.action })
    await expectNoSeriousA11yViolations(container)

    await actor.click(screen.getByRole('button', { name: text.action }))

    await expectNoSeriousA11yViolations(container)
  })

  it('states what is removed and what is kept before the confirmation', async () => {
    api()
    open(studentUser)

    await userEvent.setup().click(await screen.findByRole('button', { name: text.action }))

    expect(screen.getByText(text.body)).toBeVisible()
    expect(text.body).toMatch(/todas las asignaturas/)
    expect(text.body).toMatch(/nada más/)
  })
})

describe('Account page - delete all preferences, failures', () => {
  it('does not claim success on 500', async () => {
    api(() => errorResponse(500, 'INTERNAL_ERROR'))
    open(studentUser)

    await confirm()

    expect(await screen.findByRole('alert')).toBeVisible()
    expect(screen.queryByText(text.done)).not.toBeInTheDocument()
  })

  it.each([
    ['503', () => errorResponse(503, 'SERVICE_UNAVAILABLE')],
    ['a network failure', () => HttpResponse.error()],
  ])('says the result could not be confirmed on %s', async (_name, answer) => {
    api(answer)
    open(studentUser)

    await confirm()

    expect(await screen.findByRole('alert')).toHaveTextContent(text.unknownOutcome)
    expect(screen.queryByText(text.done)).not.toBeInTheDocument()
  })

  it('ends the session on 401 without flashing an error', async () => {
    api(() => errorResponse(401, 'UNAUTHORIZED'))
    const { currentLocation } = open(studentUser)

    await confirm()

    await waitFor(() => expect(currentLocation()).toBe('/login'))
    expect(screen.queryByText(text.done)).not.toBeInTheDocument()
  })

  it('sends one request when the confirmation is activated twice', async () => {
    const requests = api(() => new HttpResponse(null, { status: 204 }))
    open(studentUser)
    const actor = userEvent.setup()
    await actor.click(await screen.findByRole('button', { name: text.action }))

    const confirmButton = screen.getByRole('button', { name: text.confirm })
    // Two activations before React renders in between: only the synchronous guard stops the second.
    act(() => {
      fireEvent.click(confirmButton)
      fireEvent.click(confirmButton)
    })

    await screen.findByText(text.done)
    expect(requests.all).toBe(1)
  })

  it('describes what the action removes even with no panel to read them', async () => {
    api()
    open(studentUser)

    expect(await screen.findByText(text.intro)).toBeVisible()
    expect(text.unknownOutcome).toMatch(/repetir/)
    expect(text.unknownOutcome).not.toMatch(/asignatura/)
  })

  it('does not change the other sections of the page', async () => {
    api()
    open(studentUser)

    const history = await screen.findByRole('heading', { name: strings.chat.history.heading })

    expect(history).toBeVisible()
    expect(within(history.closest('section') as HTMLElement).getByRole('button')).toBeVisible()
  })
})
