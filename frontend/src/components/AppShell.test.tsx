import { act, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { strings } from '../lib/strings.es'
import {
  API,
  adminUser,
  errorResponse,
  handlers,
  studentUser,
  subject,
  teacherUser,
} from '../tests/api'
import { CHAT_PAGE, CHAT_SUBJECT, serveChat } from '../tests/chat'
import { SUBJECT, SUBJECT_PAGE, serveSubject } from '../tests/materials'
import { expectNoSeriousA11yViolations } from '../tests/a11y'
import { server } from '../tests/server'
import { renderApp } from '../tests/utils'

const SWITCHES = [
  'VITE_TEACHER_ACTIVITY_ENABLED',
  'VITE_TEACHER_TOPICS_ENABLED',
  'VITE_TEACHER_SIGNALS_ENABLED',
  'VITE_TEACHER_RECOMMENDATIONS_ENABLED',
  'VITE_PRACTICE_QUESTIONS_ENABLED',
  'VITE_STUDENT_PRACTICE_ENABLED',
  'VITE_PRACTICE_HISTORY_ENABLED',
  'VITE_LEARNING_PROGRESS_ENABLED',
  'VITE_LLM_USAGE_DASHBOARD_ENABLED',
]
const turn = (value: 'true' | 'false') => SWITCHES.forEach((name) => vi.stubEnv(name, value))

const nav = () => screen.findByRole('navigation', { name: strings.nav.label })
/** The links of the main navigation and, inside a subject, of the subject's one. */
const destinations = async () => {
  await nav()
  return screen
    .getAllByRole('navigation')
    .flatMap((element) => within(element).queryAllByRole('link'))
    .map((link) => link.getAttribute('href'))
}

afterEach(() => {
  vi.unstubAllEnvs()
})

describe('destinations of the navigation', () => {
  it('gives a student outside a subject the subjects, the account and the overview', async () => {
    turn('true')
    server.use(handlers.subjects([]))
    renderApp({ route: '/subjects', session: { user: studentUser } })

    expect(await destinations()).toEqual(['/subjects', '/account', '/practice-overview'])
  })

  it('adds the screens of the subject for a student inside one', async () => {
    turn('true')
    serveChat()
    renderApp({ route: CHAT_PAGE, session: { user: studentUser } })
    const base = `/subjects/${CHAT_SUBJECT.id}`

    expect(await destinations()).toEqual([
      '/subjects',
      '/account',
      '/practice-overview',
      `${base}/chat`,
      `${base}/practice`,
      `${base}/practice-history`,
    ])
    expect(screen.getByRole('link', { name: strings.nav.chat })).toHaveAttribute(
      'aria-current',
      'page',
    )
  })

  it('adds the enabled screens of the subject for a teacher, and no student screen', async () => {
    turn('true')
    serveSubject()
    renderApp({ route: SUBJECT_PAGE, session: { user: teacherUser } })

    expect(await destinations()).toEqual([
      '/subjects',
      '/account',
      SUBJECT_PAGE,
      `${SUBJECT_PAGE}/documents`,
      `${SUBJECT_PAGE}/activity`,
      `${SUBJECT_PAGE}/activity/topics`,
      `${SUBJECT_PAGE}/activity/signals`,
      `${SUBJECT_PAGE}/activity/recommendations`,
    ])
    expect(screen.getByRole('link', { name: strings.nav.subjectHome })).toHaveAttribute(
      'aria-current',
      'page',
    )
  })

  it('shows no link to a screen whose switch is off', async () => {
    turn('false')
    serveSubject()
    renderApp({ route: SUBJECT_PAGE, session: { user: teacherUser } })

    expect(await destinations()).toEqual([
      '/subjects',
      '/account',
      SUBJECT_PAGE,
      `${SUBJECT_PAGE}/documents`,
    ])
  })

  it('gives an administrator the usage screen only', async () => {
    turn('true')
    renderApp({ route: '/admin', session: { user: adminUser } })

    expect(await destinations()).toEqual(['/admin/usage'])
    expect(screen.getByRole('button', { name: strings.nav.signOut })).toBeVisible()
  })
})

describe('collapsing and the narrow menu', () => {
  it('has no serious accessibility violation inside a subject, open or collapsed', async () => {
    turn('true')
    serveSubject()
    const { container } = renderApp({ route: SUBJECT_PAGE, session: { user: teacherUser } })
    await screen.findByRole('navigation', { name: 'Algebra' })

    await expectNoSeriousA11yViolations(container)
    await userEvent.click(screen.getByRole('button', { name: strings.nav.collapse }))
    await expectNoSeriousA11yViolations(container)
  })

  it('collapses with the keyboard and keeps the name of every destination', async () => {
    server.use(handlers.subjects([]))
    renderApp({ route: '/subjects', session: { user: studentUser } })
    const collapse = await screen.findByRole('button', { name: strings.nav.collapse })
    expect(collapse).toHaveAttribute('aria-expanded', 'true')

    collapse.focus()
    await userEvent.keyboard('{Enter}')

    const expand = screen.getByRole('button', { name: strings.nav.expand })
    expect(expand).toHaveAttribute('aria-expanded', 'false')
    expect(expand).toHaveFocus()
    expect(within(await nav()).getByRole('link', { name: strings.nav.account })).toBeVisible()
  })

  it('closes the menu with Escape and returns the focus to its control', async () => {
    server.use(handlers.subjects([]))
    renderApp({ route: '/subjects', session: { user: studentUser } })
    const menu = await screen.findByRole('button', { name: strings.nav.menu })
    expect(menu).toHaveAttribute('aria-expanded', 'false')

    await userEvent.click(menu)
    expect(menu).toHaveAttribute('aria-expanded', 'true')
    screen.getByRole('link', { name: strings.nav.account }).focus()
    await userEvent.keyboard('{Escape}')

    expect(menu).toHaveAttribute('aria-expanded', 'false')
    expect(menu).toHaveFocus()
  })

  it('closes the menu on choosing a destination', async () => {
    server.use(handlers.subjects([]))
    renderApp({ route: '/subjects', session: { user: studentUser } })
    const menu = await screen.findByRole('button', { name: strings.nav.menu })
    await userEvent.click(menu)

    await userEvent.click(screen.getByRole('link', { name: strings.nav.account }))

    expect(menu).toHaveAttribute('aria-expanded', 'false')
    expect(menu).toHaveFocus()
  })

  it('stays collapsed when moving between the subjects and the account', async () => {
    server.use(handlers.subjects([]))
    renderApp({ route: '/subjects', session: { user: studentUser } })
    await userEvent.click(await screen.findByRole('button', { name: strings.nav.collapse }))

    await userEvent.click(screen.getByRole('link', { name: strings.nav.account }))

    await screen.findByRole('heading', { level: 1, name: strings.account.title })
    expect(screen.getByRole('button', { name: strings.nav.expand })).toBeVisible()
  })
})

describe('the name of the current subject', () => {
  const group = (name: string) => screen.findByRole('navigation', { name })

  it('is the one already loaded with the list, with no request of its own', async () => {
    serveSubject()
    server.use(handlers.subjects([subject()]))
    const asked: string[] = []
    const record = ({ request }: { request: Request }) => {
      asked.push(new URL(request.url).pathname)
    }
    server.events.on('request:start', record)
    renderApp({ route: '/subjects', session: { user: teacherUser } })

    await userEvent.click(await screen.findByRole('link', { name: 'Algebra' }))

    expect(await group('Algebra')).toBeVisible()
    expect(asked.filter((path) => path.endsWith(`/subjects/${SUBJECT.id}`))).toHaveLength(1)
    server.events.removeListener('request:start', record)
  })

  it('is generic on a direct visit and appears when the screen loads it', async () => {
    let answer = () => {}
    const released = new Promise<void>((resolve) => {
      answer = resolve
    })
    serveSubject()
    server.use(
      http.get(`${API}/subjects/${SUBJECT.id}`, async () => {
        await released
        return HttpResponse.json(SUBJECT)
      }),
    )
    renderApp({ route: SUBJECT_PAGE, session: { user: teacherUser } })

    expect(await group(strings.nav.thisSubject)).toBeVisible()
    act(() => answer())

    expect(await group('Algebra')).toBeVisible()
  })

  it('is dropped when the screen reports the subject as not available', async () => {
    let gone = false
    serveSubject()
    server.use(
      http.get(`${API}/subjects`, () => HttpResponse.json([subject()])),
      http.get(`${API}/subjects/${SUBJECT.id}`, () =>
        gone ? errorResponse(404, 'NOT_FOUND') : HttpResponse.json(SUBJECT),
      ),
    )
    const { client } = renderApp({ route: '/subjects', session: { user: teacherUser } })
    await screen.findByRole('link', { name: 'Algebra' })
    gone = true

    await userEvent.click(screen.getByRole('link', { name: 'Algebra' }))

    await screen.findByRole('heading', { name: strings.materials.notFound.title })
    expect(client.getQueryData(['subjects', teacherUser.id])).toBeDefined()
    await waitFor(() =>
      expect(within(screen.getByRole('banner')).queryByText('Algebra')).not.toBeInTheDocument(),
    )
  })

  it('is never taken from what another user loaded', async () => {
    serveSubject()
    server.use(http.get(`${API}/subjects/${SUBJECT.id}`, async () => new Promise<never>(() => {})))
    const { client } = renderApp({ route: SUBJECT_PAGE, session: { user: teacherUser } })

    act(() => {
      client.setQueryData(['subjects', 'another-user'], [subject({ name: 'Ajena' })])
      client.setQueryData(['subject', 'another-user', SUBJECT.id], subject({ name: 'Ajena' }))
    })

    expect(await group(strings.nav.thisSubject)).toBeVisible()
    expect(screen.queryByText('Ajena')).not.toBeInTheDocument()
  })
})
