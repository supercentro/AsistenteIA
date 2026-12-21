import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ColumnChart } from '../components/ColumnChart'
import { strings } from '../lib/strings.es'
import { ACTIVITY_PAGE, activity, serveActivity } from '../tests/activity'
import { documentItem, studentUser, teacherUser } from '../tests/api'
import { CHAT_PAGE, conversationItem, messageItem, serveChat, sourceItem } from '../tests/chat'
import { MATERIALS_PAGE, SUBJECT, SUBJECT_PAGE, serveSubject } from '../tests/materials'
import { renderApp } from '../tests/utils'

afterEach(() => {
  vi.unstubAllEnvs()
  vi.unstubAllGlobals()
})

const route = () => screen.findByRole('navigation', { name: strings.nav.breadcrumb })

describe('page header', () => {
  it('shows the way to a screen of a subject and names it from what is loaded', async () => {
    serveSubject([documentItem()])
    renderApp({ route: MATERIALS_PAGE, session: { user: teacherUser } })

    const crumbs = within(await route())
    expect(crumbs.getByRole('link', { name: strings.materials.back })).toHaveAttribute(
      'href',
      '/subjects',
    )
    expect(crumbs.getByRole('link', { name: SUBJECT.name })).toHaveAttribute('href', SUBJECT_PAGE)
    expect(crumbs.getByText(strings.materials.title).closest('[aria-current]')).toHaveAttribute(
      'aria-current',
      'page',
    )
  })

  it('uses the generic label when the name is not loaded', async () => {
    vi.stubEnv('VITE_TEACHER_ACTIVITY_ENABLED', 'true')
    serveActivity(activity())
    renderApp({ route: ACTIVITY_PAGE, session: { user: teacherUser } })

    const crumbs = within(await route())
    expect(crumbs.getByRole('link', { name: strings.nav.thisSubject })).toHaveAttribute(
      'href',
      SUBJECT_PAGE,
    )
  })
})

describe('activity', () => {
  it('draws the weeks as columns with the same values as the table', async () => {
    vi.stubEnv('VITE_TEACHER_ACTIVITY_ENABLED', 'true')
    serveActivity(activity())
    renderApp({ route: ACTIVITY_PAGE, session: { user: teacherUser } })

    const table = await screen.findByRole('table', { name: strings.activity.weekly.caption })
    const columns = document.querySelectorAll('[data-column]')
    // Four weeks, one of them withheld: three columns.
    expect(columns).toHaveLength(3)
    const drawn = Array.from(columns, (column) => column.previousElementSibling?.textContent ?? '')
    expect(drawn).toEqual(['14', '6', '9'])
    for (const value of drawn) expect(within(table).getByText(value)).toBeInTheDocument()
    expect(document.querySelectorAll('dl svg[aria-hidden="true"]').length).toBeGreaterThanOrEqual(2)
  })
})

describe('column chart', () => {
  const series = [{ label: 'Llamadas', tone: 'accent' as const }]

  it('is decorative, writes each value and leaves an unknown one without a column', () => {
    const { container } = render(
      <ColumnChart
        title="Por día"
        series={series}
        rows={[
          { key: 'a', label: '01/03', values: [4] },
          { key: 'b', label: '02/03', values: [null] },
        ]}
        unknown="Desconocido"
      />,
    )

    expect(container.querySelector('[data-plot]')).toHaveAttribute('aria-hidden', 'true')
    expect(container.querySelectorAll('[data-column]')).toHaveLength(1)
    expect(container).toHaveTextContent('4')
    expect(container).toHaveTextContent('Desconocido')
    expect(screen.queryByText('0')).not.toBeInTheDocument()
  })

  it.each([12, 30, 90])('keeps room for each of %i periods instead of squeezing them', (count) => {
    const rows = Array.from({ length: count }, (_, at) => ({
      key: String(at),
      label: `día ${at}`,
      values: [at],
    }))
    const { container } = render(
      <ColumnChart title="Por día" series={series} rows={rows} unknown="Desconocido" />,
    )

    // Every period keeps its label and a minimum width; what does not fit scrolls.
    expect(screen.getByText(`día ${count - 1}`)).toBeInTheDocument()
    expect(screen.getByText('día 1')).toBeInTheDocument()
    const plot = container.querySelector<HTMLElement>('[data-plot]')!
    expect(plot.style.minWidth).toBe(`${count * 4.75}rem`)
    expect(plot.parentElement).toHaveClass('overflow-x-auto')
  })
})

describe('chat messages', () => {
  it('shows the time the server gave and none for a message it has not returned', async () => {
    const conversation = conversationItem({ id: 'c1', last_message_preview: 'Primera' })
    serveChat({
      conversations: [conversation],
      messages: {
        c1: [
          messageItem({ id: 'u1', created_at: '2026-03-02T10:24:00Z' }),
          messageItem({ id: 'u2', content: 'Sin hora', created_at: '' }),
        ],
      },
    })
    renderApp({ route: CHAT_PAGE, session: { user: studentUser } })
    await userEvent.click(await screen.findByRole('button', { name: 'Primera' }))

    const log = screen.getByRole('log')
    await within(log).findByText('Sin hora')
    expect(log.querySelectorAll('time')).toHaveLength(1)
    expect(log.querySelector('time')).toHaveAttribute('dateTime', '2026-03-02T10:24:00Z')
    expect(log.querySelectorAll('svg[aria-hidden="true"]').length).toBeGreaterThanOrEqual(2)
  })

  it('shows the cited snippet of the side panel without opening anything', async () => {
    vi.stubGlobal('matchMedia', (query: string) => ({
      matches: true,
      media: query,
      addEventListener: () => undefined,
      removeEventListener: () => undefined,
    }))
    const conversation = conversationItem({ id: 'c1', last_message_preview: 'Primera' })
    serveChat({
      conversations: [conversation],
      messages: {
        c1: [
          messageItem({
            id: 'a1',
            role: 'assistant',
            attribution: 'cited',
            sources: [sourceItem({ snippet: 'Fragmento visible' })],
          }),
        ],
      },
    })
    renderApp({ route: CHAT_PAGE, session: { user: studentUser } })
    await userEvent.click(await screen.findByRole('button', { name: 'Primera' }))

    const panel = await screen.findByRole('region', { name: strings.chat.sources.panel })
    const snippet = await within(panel).findByText('Fragmento visible')
    expect(snippet.closest('details')).toBeNull()
  })
})

describe('materials list', () => {
  it('shows short actions that still name their document, and a Spanish file control', async () => {
    vi.stubEnv('VITE_PRACTICE_QUESTIONS_ENABLED', 'true')
    serveSubject([documentItem()])
    renderApp({ route: MATERIALS_PAGE, session: { user: teacherUser } })

    const remove = await screen.findByRole('button', {
      name: strings.materials.remove.action('apuntes.pdf'),
    })
    expect(remove).toHaveTextContent(strings.materials.remove.short)
    expect(
      screen.getByRole('link', { name: strings.practice.documentLink('apuntes.pdf') }),
    ).toHaveTextContent(strings.practice.shortLink)
    expect(screen.getByText(strings.materials.upload.choose)).toBeVisible()
  })
})

describe('names of the file control and the editor', () => {
  it('names the file control with the visible text of its button', async () => {
    serveSubject()
    renderApp({ route: MATERIALS_PAGE, session: { user: teacherUser } })

    const input = await screen.findByLabelText(strings.materials.upload.fileLabel)

    expect(input).toHaveAccessibleName(
      `${strings.materials.upload.fileLabel} ${strings.materials.upload.choose}`,
    )
  })
})
