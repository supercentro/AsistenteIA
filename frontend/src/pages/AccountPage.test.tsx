import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, delay, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { PRIVACY_POLICY_VERSION } from '../lib/privacyPolicy'
import { endSession, getSnapshot, setUser, startSession } from '../lib/session'
import { strings } from '../lib/strings.es'
import type { User } from '../types/api'
import {
  API,
  TOKEN_VALUE,
  errorBody,
  handlers,
  outdatedStudent,
  studentUser,
  teacherUser,
  unconsentedStudent,
} from '../tests/api'
import { expectNoSeriousA11yViolations } from '../tests/a11y'
import { server } from '../tests/server'
import { renderApp } from '../tests/utils'

const text = strings.account.consent

const withdrawn: User = {
  ...studentUser,
  consent_version: null,
  consent_withdrawn_at: '2026-11-30T12:00:00Z',
}

/** A student whose session copy was emptied by a 403 CONSENT_REQUIRED. */
const staleSession: User = { ...outdatedStudent, consent_version: null }

interface Requests {
  profile: number
  withdrawals: number
}

function api(profile: User, answer: () => Response = () => HttpResponse.json(withdrawn)): Requests {
  const requests: Requests = { profile: 0, withdrawals: 0 }
  server.use(
    http.get(`${API}/users/me`, () => {
      requests.profile += 1
      return HttpResponse.json(profile)
    }),
    http.delete(`${API}/users/me/consent`, () => {
      requests.withdrawals += 1
      return answer()
    }),
    handlers.subjects([]),
  )
  return requests
}

function open(user: User) {
  return renderApp({ route: '/account', session: { user } })
}

async function confirmWithdrawal() {
  const actor = userEvent.setup()
  await actor.click(await screen.findByRole('button', { name: text.action }))
  await actor.click(screen.getByRole('button', { name: text.confirm }))
  return actor
}

const withdrawButton = () => screen.queryByRole('button', { name: text.action })

describe('Account page - who can reach it', () => {
  it('is reachable by a held student from the consent screen, and nothing else is', async () => {
    api(unconsentedStudent)
    const { currentLocation } = renderApp({
      route: '/consent',
      session: { user: unconsentedStudent },
    })
    const actor = userEvent.setup()

    await actor.click(await screen.findByRole('link', { name: strings.consent.account }))

    expect(
      await screen.findByRole('heading', { level: 1, name: strings.account.title }),
    ).toBeVisible()
    expect(currentLocation()).toBe('/account')
    await actor.click(screen.getByRole('link', { name: strings.nav.subjects }))
    await waitFor(() => expect(currentLocation()).toBe('/consent'))
  })

  it('sends someone without a session to sign in, without any request', async () => {
    const requests = api(studentUser)
    const { currentLocation } = renderApp({ route: '/account' })

    await waitFor(() => expect(currentLocation()).toBe('/login'))
    expect(requests.profile).toBe(0)
  })

  it.each([
    ['a student', studentUser],
    ['a teacher', teacherUser],
  ])('is linked from the navigation of %s', async (_name, user) => {
    api(user)
    renderApp({ route: '/subjects', session: { user } })

    const nav = await screen.findByRole('navigation', { name: strings.nav.label })
    expect(within(nav).getByRole('link', { name: strings.nav.account })).toHaveAttribute(
      'href',
      '/account',
    )
  })
})

describe('Account page - the actions', () => {
  it('offers a student conversation deletion, withdrawal and account deletion', async () => {
    api(studentUser)
    open(studentUser)

    expect(await screen.findByRole('button', { name: text.action })).toBeVisible()
    expect(screen.getByRole('button', { name: strings.chat.history.action })).toBeVisible()
    expect(screen.getByRole('button', { name: strings.account.deletion.action })).toBeVisible()
  })

  it('offers a teacher no conversation deletion', async () => {
    api(teacherUser)
    open(teacherUser)

    expect(await screen.findByRole('button', { name: text.action })).toBeVisible()
    expect(
      screen.queryByRole('button', { name: strings.chat.history.action }),
    ).not.toBeInTheDocument()
  })

  it('does not style the withdrawal as destructive, since it deletes nothing', async () => {
    api(studentUser)
    open(studentUser)
    const actor = userEvent.setup()
    await actor.click(await screen.findByRole('button', { name: text.action }))

    expect(screen.getByRole('button', { name: text.confirm })).not.toHaveClass('bg-danger')
  })

  it('makes no request when the confirmation is cancelled', async () => {
    const requests = api(studentUser)
    open(studentUser)
    const actor = userEvent.setup()

    await actor.click(await screen.findByRole('button', { name: text.action }))
    expect(screen.getByText(text.bodyStudent)).toBeVisible()
    await actor.click(screen.getByRole('button', { name: text.cancel }))

    expect(requests.withdrawals).toBe(0)
    expect(withdrawButton()).toBeVisible()
  })

  it('withdraws, says nothing was deleted, holds the student and stops offering it', async () => {
    const requests = api(studentUser)
    const { currentLocation } = open(studentUser)

    await confirmWithdrawal()

    expect(await screen.findByText(text.doneStudent)).toBeVisible()
    expect(requests.withdrawals).toBe(1)
    expect(getSnapshot().user).toEqual(withdrawn)
    expect(withdrawButton()).not.toBeInTheDocument()
    expect(screen.getByText(text.withdrawn)).toBeVisible()
    expect(currentLocation()).toBe('/account')
    expect(screen.getByRole('link', { name: text.acceptAgain })).toHaveAttribute('href', '/consent')
  })

  it('offers nothing to withdraw when there never was an acceptance', async () => {
    api(unconsentedStudent)
    open(unconsentedStudent)

    expect(await screen.findByText(text.none)).toBeVisible()
    expect(withdrawButton()).not.toBeInTheDocument()
  })

  it('does not touch the session of another user with a late answer', async () => {
    api(studentUser)
    server.use(
      http.delete(`${API}/users/me/consent`, async () => {
        await delay(50)
        return HttpResponse.json(withdrawn)
      }),
    )
    open(studentUser)
    await confirmWithdrawal()

    endSession('signed-out')
    startSession(`${TOKEN_VALUE}-other`, 3600)
    setUser(teacherUser)
    await delay(120)

    expect(getSnapshot().user).toEqual(teacherUser)
  })
})

describe('Account page - it follows the stored profile, not the session copy', () => {
  it('offers the withdrawal after the policy changed during the session', async () => {
    api(outdatedStudent)
    open(staleSession)

    expect(await screen.findByRole('button', { name: text.action })).toBeVisible()
    expect(getSnapshot().user?.consent_version).toBeNull() // reading releases nothing
  })

  it('shows an error with retry and offers no withdrawal when the profile cannot be read', async () => {
    server.use(
      http.get(`${API}/users/me`, () => HttpResponse.json(errorBody('X'), { status: 500 })),
    )
    open(staleSession)

    expect(await screen.findByText(text.loadError)).toBeVisible()
    expect(screen.getByRole('button', { name: strings.states.retry })).toBeVisible()
    expect(withdrawButton()).not.toBeInTheDocument()
    expect(getSnapshot().user?.consent_version).toBeNull()
  })

  it('keeps the student held, without repeating requests, when the server has the current version', async () => {
    const requests = api(studentUser)
    const { currentLocation } = open(staleSession)

    await screen.findByRole('button', { name: text.action })
    await delay(60)

    expect(requests.profile).toBe(1)
    expect(getSnapshot().user?.consent_version).toBeNull()
    expect(currentLocation()).toBe('/account')
  })

  it('does not hold a student with the current version and a stale withdrawal time', async () => {
    const user: User = { ...studentUser, consent_withdrawn_at: '2026-11-01T00:00:00Z' }
    api(user)
    const { currentLocation } = renderApp({ route: '/subjects', session: { user } })

    await screen.findByRole('navigation', { name: strings.nav.label })
    expect(currentLocation()).toBe('/subjects')
    await userEvent.click(screen.getByRole('link', { name: strings.nav.account }))
    expect(await screen.findByRole('button', { name: text.action })).toBeVisible()
    expect(screen.getByText(text.recorded(PRIVACY_POLICY_VERSION))).toBeVisible()
  })
})

describe('Account page - accepting again when the session copy did not see the withdrawal', () => {
  const acceptAgain = () => screen.findByRole('link', { name: text.acceptAgain })

  it('reaches the consent screen after a withdrawal made elsewhere', async () => {
    api(withdrawn)
    const { currentLocation } = open(studentUser)

    await userEvent.click(await acceptAgain())

    await waitFor(() => expect(currentLocation()).toBe('/consent'))
    expect(getSnapshot().user?.consent_version).toBeNull()
  })

  it('reaches it after an unknown outcome that had in fact been applied', async () => {
    let stored: User = studentUser
    server.use(
      http.get(`${API}/users/me`, () => HttpResponse.json(stored)),
      http.delete(`${API}/users/me/consent`, () => {
        stored = withdrawn
        return HttpResponse.json(errorBody('SERVICE_UNAVAILABLE'), { status: 503 })
      }),
      handlers.subjects([]),
    )
    const { currentLocation } = open(studentUser)
    const actor = await confirmWithdrawal()

    await actor.click(await screen.findByRole('button', { name: text.check }))
    expect(screen.getByRole('heading', { level: 2, name: text.heading })).toHaveFocus()
    await actor.click(await acceptAgain())

    await waitFor(() => expect(currentLocation()).toBe('/consent'))
  })
})

describe('Account page - failures never claim success', () => {
  it('shows the error and keeps the data on a 500', async () => {
    api(studentUser, () => HttpResponse.json(errorBody('INTERNAL_ERROR'), { status: 500 }))
    open(studentUser)

    await confirmWithdrawal()

    expect(await screen.findByRole('alert')).toBeVisible()
    expect(screen.queryByText(text.doneStudent)).not.toBeInTheDocument()
    expect(getSnapshot().user?.consent_version).toBe(PRIVACY_POLICY_VERSION)
    expect(screen.getByRole('button', { name: text.confirm })).toBeEnabled() // retry
  })

  it.each([
    ['503', () => HttpResponse.json(errorBody('SERVICE_UNAVAILABLE'), { status: 503 })],
    ['no answer', () => HttpResponse.error()],
  ])('says the result is unknown and how to check it on %s', async (_name, answer) => {
    const requests = api(studentUser, answer)
    open(studentUser)

    const actor = await confirmWithdrawal()

    expect(await screen.findByText(text.unknownOutcome)).toBeVisible()
    expect(screen.queryByText(text.doneStudent)).not.toBeInTheDocument()
    // checking comes before repeating
    expect(screen.getByRole('button', { name: text.confirm })).toBeDisabled()
    const before = requests.profile
    await actor.click(screen.getByRole('button', { name: text.check }))
    await waitFor(() => expect(requests.profile).toBe(before + 1))
  })

  it.each([
    ['503', () => HttpResponse.json(errorBody('SERVICE_UNAVAILABLE'), { status: 503 })],
    ['no answer', () => HttpResponse.error()],
  ])('says the result of deleting the history is unknown on %s', async (_name, answer) => {
    api(studentUser)
    server.use(http.delete(`${API}/users/me/conversations`, answer))
    open(studentUser)
    const actor = userEvent.setup()

    await actor.click(await screen.findByRole('button', { name: strings.chat.history.action }))
    await actor.click(screen.getByRole('button', { name: strings.chat.history.confirm }))

    expect(await screen.findByText(strings.chat.history.unknownOutcome)).toBeVisible()
    expect(screen.queryByText(strings.chat.history.done)).not.toBeInTheDocument()
  })

  it('has no serious accessibility violation', async () => {
    api(studentUser)
    const { container } = open(studentUser)
    await screen.findByRole('button', { name: text.action })

    await expectNoSeriousA11yViolations(container)
  })
})

describe('Consent screen - wording after a withdrawal', () => {
  const consentScreen = (user: User) => renderApp({ route: '/consent', session: { user } })

  it.each([
    ['after withdrawing here', withdrawn],
    ['from a tab that did not see the withdrawal', { ...studentUser, consent_version: null }],
  ])('does not claim that the policy changed %s', async (_name, sessionUser) => {
    api(withdrawn)
    consentScreen(sessionUser)

    expect(await screen.findByText(strings.consent.withdrawn)).toBeVisible()
    expect(screen.queryByText(strings.consent.changed)).not.toBeInTheDocument()
  })

  it('claims neither when the stored profile cannot be read', async () => {
    server.use(
      http.get(`${API}/users/me`, () => HttpResponse.json(errorBody('X'), { status: 500 })),
    )
    consentScreen(staleSession)

    expect(await screen.findByText(strings.consent.neutral)).toBeVisible()
    await delay(60)
    expect(screen.queryByText(strings.consent.changed)).not.toBeInTheDocument()
    expect(screen.queryByText(strings.consent.withdrawn)).not.toBeInTheDocument()
  })

  it('does not read the profile of a student who never accepted', async () => {
    const requests = api(unconsentedStudent)
    consentScreen(unconsentedStudent)

    expect(await screen.findByText(strings.consent.firstTime)).toBeVisible()
    await delay(60)
    expect(requests.profile).toBe(0)
  })
})
