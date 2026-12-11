import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { strings } from '../lib/strings.es'
import { expectNoSeriousA11yViolations } from '../tests/a11y'
import { API, adminUser, handlers, studentUser, teacherUser } from '../tests/api'
import { server } from '../tests/server'
import { renderApp } from '../tests/utils'
import { emptyUsage, usage } from '../tests/usage'

const text = strings.usage
const URL_PATH = `${API}/admin/llm-usage`

function serve(body = usage()): URL[] {
  const seen: URL[] = []
  server.use(
    http.get(URL_PATH, ({ request }) => {
      seen.push(new URL(request.url))
      return HttpResponse.json(body)
    }),
  )
  return seen
}

function open() {
  return renderApp({ route: '/admin/usage', session: { user: adminUser } })
}

const table = (name: string) => screen.getByRole('table', { name })

describe('Usage dashboard with the interface setting off', () => {
  beforeEach(() => {
    vi.stubEnv('VITE_LLM_USAGE_DASHBOARD_ENABLED', '')
  })

  it('has no route, no link and requests nothing', async () => {
    const seen = serve()
    open()

    expect(await screen.findByRole('heading', { name: strings.notFound.title })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: strings.nav.usage })).not.toBeInTheDocument()
    expect(seen).toEqual([])
  })

  it('keeps the administrator home without tools', async () => {
    renderApp({ route: '/admin', session: { user: adminUser } })

    expect(await screen.findByText(strings.admin.empty)).toBeInTheDocument()
    expect(within(screen.getByRole('banner')).queryAllByRole('link')).toEqual([])
  })
})

describe('Usage dashboard', () => {
  beforeEach(() => {
    vi.stubEnv('VITE_LLM_USAGE_DASHBOARD_ENABLED', 'true')
  })

  it('is linked from the navigation and the home of an administrator', async () => {
    serve()
    const { currentLocation } = renderApp({ route: '/admin', session: { user: adminUser } })

    expect(await screen.findByRole('link', { name: strings.admin.toUsage })).toBeInTheDocument()
    expect(screen.queryByText(strings.admin.empty)).not.toBeInTheDocument()
    const banner = within(screen.getByRole('banner'))
    expect(banner.getAllByRole('link')).toHaveLength(1)
    await userEvent.click(banner.getByRole('link', { name: strings.nav.usage }))

    expect(await screen.findByRole('heading', { level: 1, name: text.title })).toBeInTheDocument()
    expect(currentLocation()).toBe('/admin/usage')
  })

  it.each([
    ['student', studentUser],
    ['teacher', teacherUser],
  ] as const)('is neither offered nor opened to a %s', async (_role, user) => {
    const seen = serve()
    server.use(handlers.subjects([]))
    renderApp({ route: '/admin/usage', session: { user } })

    expect(
      await screen.findByRole('heading', { name: strings.forbidden.title }),
    ).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: strings.nav.usage })).not.toBeInTheDocument()
    expect(seen).toEqual([])
  })

  it('shows indicators, the series as tables, errors by type and the budget', async () => {
    const seen = serve()
    const { container } = open()

    expect(await screen.findByRole('table', { name: text.byDayCalls })).toBeInTheDocument()
    for (const name of [
      text.byDayTokens,
      text.byDayCost,
      text.byDayLatency,
      text.byOutcome,
      text.detail,
    ]) {
      expect(table(name)).toBeInTheDocument()
    }
    expect(
      within(table(text.byDayTokens)).getByRole('columnheader', { name: text.callsWithoutTokens }),
    ).toBeInTheDocument()
    expect(screen.getByText(text.estimate)).toBeInTheDocument()
    expect(screen.getByText(text.budget.states.passed)).toBeInTheDocument()
    expect(screen.getByText(text.budget.states.cannot_be_checked)).toBeInTheDocument()
    expect(screen.getByText(text.withoutCost(2))).toBeInTheDocument()
    expect(screen.getByText(text.fakeCalls(1))).toBeInTheDocument()
    expect(screen.getByRole('heading', { level: 1 })).toHaveFocus()
    expect(seen).toHaveLength(1)
    expect(seen[0]?.search).toBe('')
    await expectNoSeriousA11yViolations(container)
  })

  it('never shows an unknown figure as zero or with a bar', async () => {
    serve()
    open()

    const cost = await screen.findByRole('table', { name: text.byDayCost })
    const rows = within(cost).getAllByRole('row')
    const unknown = rows[1] as HTMLElement
    expect(within(unknown).getByText(text.unknown)).toBeInTheDocument()
    expect(unknown.querySelector('[data-bar]')).toBeNull()
    expect(rows[2]?.querySelector('[data-bar]')).not.toBeNull()
  })

  it('says that current calls are not recorded', async () => {
    serve(usage({ recording: false }))
    open()

    expect(await screen.findByText(text.notRecording)).toBeInTheDocument()
  })

  it('says there is no data and draws no figure', async () => {
    serve(emptyUsage())
    open()

    expect(await screen.findByText(text.noData)).toBeInTheDocument()
    expect(screen.queryByRole('table')).not.toBeInTheDocument()
    expect(screen.getByText(text.budget.heading)).toBeInTheDocument()
  })

  it('sends the chosen days and model, and removes them', async () => {
    const seen = serve()
    open()
    await screen.findByRole('table', { name: text.detail })

    await userEvent.type(screen.getByLabelText(text.from), '2026-12-01')
    await userEvent.type(screen.getByLabelText(text.to), '2026-12-10')
    await userEvent.selectOptions(screen.getByLabelText(text.model), 'm1')
    await userEvent.click(screen.getByRole('button', { name: text.apply }))

    await vi.waitFor(() => expect(seen).toHaveLength(2))
    expect(Object.fromEntries(seen[1]?.searchParams ?? [])).toEqual({
      from: '2026-12-01',
      to: '2026-12-10',
      model: 'm1',
    })
    await userEvent.click(screen.getByRole('button', { name: text.reset }))
    expect(screen.getByLabelText(text.from)).toHaveValue('')
  })

  it('refuses a reversed range without a request', async () => {
    const seen = serve()
    open()
    await screen.findByRole('table', { name: text.detail })

    await userEvent.type(screen.getByLabelText(text.from), '2026-12-10')
    await userEvent.type(screen.getByLabelText(text.to), '2026-12-01')
    await userEvent.click(screen.getByRole('button', { name: text.apply }))

    expect(await screen.findByText(text.reversed)).toBeInTheDocument()
    expect(seen).toHaveLength(1)
  })

  it.each([
    [404, 'NOT_FOUND', text.notEnabled],
    [422, 'VALIDATION_ERROR', text.invalidFilter],
  ])('explains a %s and keeps no figure', async (status, code, message) => {
    server.use(http.get(URL_PATH, () => HttpResponse.json({ code, message: 'x' }, { status })))
    open()

    expect(await screen.findByText(message)).toBeInTheDocument()
    expect(screen.queryByRole('table')).not.toBeInTheDocument()
  })

  it('offers to retry after a failure', async () => {
    server.use(http.get(URL_PATH, () => HttpResponse.json({}, { status: 500 })))
    open()
    const retry = await screen.findByRole('button', { name: strings.states.retry })

    serve()
    await userEvent.click(retry)

    expect(await screen.findByRole('table', { name: text.detail })).toBeInTheDocument()
  })
})
