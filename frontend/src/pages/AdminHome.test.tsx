import { screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { strings } from '../lib/strings.es'
import { expectNoSeriousA11yViolations } from '../tests/a11y'
import { adminUser, handlers, studentUser, subject, teacherUser } from '../tests/api'
import { server } from '../tests/server'
import { renderApp } from '../tests/utils'

/** Every API request made while the screen was shown (the session is already in memory). */
function recordRequests(): string[] {
  const requests: string[] = []
  server.events.on('request:start', ({ request }) => requests.push(request.url))
  return requests
}

describe('Administrator home', () => {
  it.each(['/', '/login', '/register', '/consent'])(
    'sends an administrator from %s to the administrator home',
    async (route) => {
      const requests = recordRequests()
      const { currentLocation } = renderApp({ route, session: { user: adminUser } })

      const heading = await screen.findByRole('heading', { name: strings.admin.title })
      expect(heading).toBeInTheDocument()
      expect(screen.getByText(strings.admin.empty)).toBeInTheDocument()
      expect(currentLocation()).toBe('/admin')
      expect(requests).toEqual([])
    },
  )

  it('offers only sign-out: no subject list, no account page', async () => {
    const { container } = renderApp({ route: '/admin', session: { user: adminUser } })

    await screen.findByRole('heading', { name: strings.admin.title })
    const banner = within(screen.getByRole('banner'))
    expect(banner.getByRole('button', { name: strings.nav.signOut })).toBeInTheDocument()
    expect(banner.queryAllByRole('link')).toEqual([])
    await expectNoSeriousA11yViolations(container)
  })

  it.each(['/subjects', '/account', `/subjects/${subject().id}`, `/subjects/${subject().id}/chat`])(
    'refuses %s to an administrator without requesting anything',
    async (route) => {
      const requests = recordRequests()
      renderApp({ route, session: { user: adminUser } })

      expect(
        await screen.findByRole('heading', { name: strings.forbidden.title }),
      ).toBeInTheDocument()
      expect(requests).toEqual([])
    },
  )

  it.each([
    ['student', studentUser],
    ['teacher', teacherUser],
  ] as const)('refuses the administrator home to a %s', async (_role, user) => {
    renderApp({ route: '/admin', session: { user } })

    expect(
      await screen.findByRole('heading', { name: strings.forbidden.title }),
    ).toBeInTheDocument()
    expect(screen.queryByText(strings.admin.empty)).not.toBeInTheDocument()
  })

  it.each([
    ['student', studentUser, strings.subjects.titleStudent],
    ['teacher', teacherUser, strings.subjects.titleTeacher],
  ] as const)('keeps the subject list as the home of a %s', async (_role, user, title) => {
    server.use(handlers.subjects([]))
    const { currentLocation } = renderApp({ route: '/', session: { user } })

    expect(await screen.findByRole('heading', { name: title })).toBeInTheDocument()
    expect(currentLocation()).toBe('/subjects')
    expect(screen.getByRole('link', { name: strings.nav.account })).toBeInTheDocument()
  })
})
