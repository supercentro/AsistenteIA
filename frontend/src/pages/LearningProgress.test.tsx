import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse } from 'msw'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { strings } from '../lib/strings.es'
import { expectNoSeriousA11yViolations } from '../tests/a11y'
import { studentUser, teacherUser } from '../tests/api'
import {
  EVOLUTION_PAGE,
  OVERVIEW_PAGE,
  noAttempts,
  overviewItems,
  serveProgress,
  threeAttempts,
  twoAttempts,
} from '../tests/learningProgress'
import { SUBJECT } from '../tests/materials'
import { HISTORY_PAGE, serveHistory } from '../tests/practiceHistory'
import { renderApp } from '../tests/utils'

const text = strings.learningProgress

function open(route: string, { progress = 'true', user = studentUser } = {}) {
  vi.stubEnv('VITE_PRACTICE_QUESTIONS_ENABLED', 'true')
  vi.stubEnv('VITE_STUDENT_PRACTICE_ENABLED', 'true')
  vi.stubEnv('VITE_PRACTICE_HISTORY_ENABLED', 'true')
  vi.stubEnv('VITE_LEARNING_PROGRESS_ENABLED', progress)
  return renderApp({ route, session: { user } })
}

afterEach(() => {
  vi.unstubAllEnvs()
})

describe('evolution of a document', () => {
  it('shows the chart and the same points as a table, session and cumulative apart', async () => {
    serveProgress()
    open(EVOLUTION_PAGE)

    const heading = await screen.findByRole('heading', { name: text.evolution.title('apunte.pdf') })
    expect(heading).toBeVisible()
    expect(heading).toHaveFocus()
    expect(screen.getByRole('img', { name: text.evolution.chartLabel(3, 0, 67) })).toBeVisible()
    const table = screen.getByRole('table', { name: text.evolution.table.caption })
    const rows = within(table).getAllByRole('row')
    expect(rows).toHaveLength(4)
    expect(
      within(rows[0]!)
        .getAllByRole('columnheader')
        .map((c) => c.textContent),
    ).toEqual([
      text.evolution.table.attempt,
      text.evolution.table.date,
      text.evolution.table.session,
      text.evolution.table.cumulative,
    ])
    expect(within(rows[3]!).getByText(text.evolution.table.sessionCell(2, 2, 100))).toBeVisible()
    expect(within(rows[3]!).getByText(text.evolution.table.cumulativeCell(4, 6, 67))).toBeVisible()
    expect(screen.getByText(text.evolution.legendSession)).toBeVisible()
    expect(screen.getByText(text.evolution.legendCumulative)).toBeVisible()
  })

  it('states the difference neutrally with three attempts or more', async () => {
    serveProgress()
    open(EVOLUTION_PAGE)

    expect(await screen.findByText(text.evolution.change(67))).toBeVisible()
    expect(screen.queryByText(text.evolution.tooFew)).toBeNull()
  })

  it.each([
    [67, '+67'],
    [-34, '−34'],
    [0, '0'],
  ])('writes a change of %i points as %s', (points, written) => {
    expect(text.evolution.change(points)).toContain(`${written} puntos porcentuales`)
  })

  it('says there are too few attempts to state a change', async () => {
    serveProgress(twoAttempts)
    open(EVOLUTION_PAGE)

    expect(await screen.findByText(text.evolution.tooFew)).toBeVisible()
    expect(screen.queryByText(/Diferencia del acumulado/)).toBeNull()
  })

  it('shows the coverage as a count and says an edited question stops counting', async () => {
    serveProgress()
    open(EVOLUTION_PAGE)

    expect(await screen.findByText(text.evolution.coverage(4, 10))).toBeVisible()
    expect(screen.getByText(text.evolution.coverageNote)).toBeVisible()
  })

  it('shows no percentage for a document without published questions or attempts', async () => {
    serveProgress(noAttempts)
    open(EVOLUTION_PAGE)

    expect(await screen.findByText(text.evolution.empty)).toBeVisible()
    expect(screen.getByText(text.evolution.noPublished)).toBeVisible()
    expect(screen.queryByRole('table')).toBeNull()
    expect(screen.queryByRole('img')).toBeNull()
    expect(screen.queryByText(/%/)).toBeNull()
  })

  it('says it covers the stored attempts and that results are practice, not a grade', async () => {
    serveProgress()
    open(EVOLUTION_PAGE)

    expect(await screen.findByText(text.evolution.stored)).toBeVisible()
    expect(screen.getByText(text.notice)).toBeVisible()
  })

  it('has no serious accessibility violation', async () => {
    serveProgress()
    const { container } = open(EVOLUTION_PAGE)
    await screen.findByRole('table')

    await expectNoSeriousA11yViolations(container)
  })

  it('reads only, with nothing in the request that names the student', async () => {
    const state = serveProgress()
    open(EVOLUTION_PAGE)
    await screen.findByRole('table')

    expect(state.requests).toEqual([`GET /api/v1${EVOLUTION_PAGE}`])
  })

  it('keeps nothing once the page is left: no cached query and nothing in the browser storage', async () => {
    serveProgress()
    const { client, unmount } = open(EVOLUTION_PAGE)
    await screen.findByRole('table')

    unmount()

    await waitFor(() => expect(client.getQueryCache().getAll()).toEqual([]))
    expect(JSON.stringify([{ ...localStorage }, { ...sessionStorage }])).not.toMatch(
      /percent|cumulative|apunte/,
    )
  })

  it('shows the unavailable screen for an unknown document', async () => {
    serveProgress(() => HttpResponse.json({ code: 'NOT_FOUND', message: 'x' }, { status: 404 }))
    open(EVOLUTION_PAGE)

    expect(await screen.findByText(text.missing)).toBeVisible()
  })

  it('shows an error, not the old figures, when a later reading fails', async () => {
    let fail = false
    serveProgress(() =>
      fail
        ? HttpResponse.json({ code: 'INTERNAL_ERROR', message: 'x' }, { status: 500 })
        : HttpResponse.json(threeAttempts),
    )
    const { client } = open(EVOLUTION_PAGE)
    await screen.findByRole('table')

    fail = true
    await client.refetchQueries()

    await waitFor(() => expect(screen.getByRole('alert')).toBeVisible())
    expect(screen.queryByRole('table')).toBeNull()
  })
})

describe('overview of the subjects', () => {
  it('lists the subjects with their cumulative figure and a link to the saved practice', async () => {
    serveProgress()
    open(OVERVIEW_PAGE)

    const heading = await screen.findByRole('heading', { name: text.overview.title })
    expect(heading).toHaveFocus()
    const list = screen.getByRole('list', { name: text.overview.listLabel })
    const item = within(list).getByRole('listitem')
    expect(within(item).getByText(SUBJECT.name)).toBeVisible()
    expect(within(item).getByText(text.overview.figure(4, 6, 67))).toBeVisible()
    expect(
      within(item).getByRole('link', { name: text.overview.open(SUBJECT.name) }),
    ).toHaveAttribute('href', `/subjects/${SUBJECT.id}/practice-history`)
  })

  it('says so when nothing was saved and shows no percentage', async () => {
    serveProgress(threeAttempts, [], 0)
    open(OVERVIEW_PAGE)

    expect(await screen.findByText(text.overview.empty)).toBeVisible()
    expect(screen.queryByText(/%/)).toBeNull()
  })

  it('pages with the oldest and newest controls', async () => {
    const many = Array.from({ length: 20 }, (_, index) => ({
      ...overviewItems[0]!,
      subject_id: `00000000-0000-4000-8000-0000000000${10 + index}`,
      subject_name: `Asignatura ${index}`,
    }))
    const state = serveProgress(threeAttempts, many, 25)
    const user = userEvent.setup()
    open(OVERVIEW_PAGE)

    await screen.findByText('Asignatura 0')
    expect(screen.getByText(text.overview.range(1, 20, 25))).toBeVisible()
    await user.click(screen.getByRole('button', { name: text.overview.older }))

    await waitFor(() =>
      expect(state.requests.at(-1)).toBe(
        'GET /api/v1/users/me/practice-overview?limit=20&offset=20',
      ),
    )
  })

  it('has no serious accessibility violation', async () => {
    serveProgress()
    const { container } = open(OVERVIEW_PAGE)
    await screen.findByRole('list', { name: text.overview.listLabel })

    await expectNoSeriousA11yViolations(container)
  })
})

describe('the switch and the entries', () => {
  it('has no route, entry or request with the switch off', async () => {
    const state = serveProgress()
    open(OVERVIEW_PAGE, { progress: 'false' })

    expect(await screen.findByRole('heading', { name: strings.notFound.title })).toBeVisible()
    expect(state.requests).toEqual([])
  })

  it('has no evolution route with the switch off', async () => {
    const state = serveProgress()
    open(EVOLUTION_PAGE, { progress: 'false' })

    expect(await screen.findByRole('heading', { name: strings.notFound.title })).toBeVisible()
    expect(state.requests).toEqual([])
  })

  it('does not need the progress switch to keep the saved practice working', async () => {
    serveHistory()
    open(HISTORY_PAGE, { progress: 'false' })

    expect(
      await screen.findByRole('heading', { name: strings.practiceHistory.title }),
    ).toBeVisible()
    expect(screen.queryByRole('link', { name: /Ver la evolución/ })).toBeNull()
  })

  it('links the evolution of each document from the cumulative figures', async () => {
    serveHistory()
    serveProgress()
    open(HISTORY_PAGE)

    const link = await screen.findByRole('link', { name: text.evolutionLink('apunte.pdf') })
    expect(link).toHaveAttribute('href', EVOLUTION_PAGE)
    expect(screen.getAllByRole('link', { name: text.evolutionLink('apunte.pdf') })).toHaveLength(1)
  })

  it('links the overview from the subjects page', async () => {
    serveProgress()
    open('/subjects')

    expect(await screen.findByRole('link', { name: text.link })).toHaveAttribute(
      'href',
      OVERVIEW_PAGE,
    )
  })

  it('shows no overview link to a teacher or with the switch off', async () => {
    serveProgress()
    open('/subjects', { progress: 'false' })
    await screen.findByRole('heading', { name: strings.subjects.titleStudent })
    expect(screen.queryByRole('link', { name: text.link })).toBeNull()
  })

  it('does not give a teacher the routes', async () => {
    const state = serveProgress()
    open(OVERVIEW_PAGE, { user: teacherUser })

    await waitFor(() => expect(screen.queryByRole('status')).toBeNull())
    expect(state.requests).toEqual([])
  })
})
