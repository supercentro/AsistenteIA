import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { strings } from '../lib/strings.es'
import { expectNoSeriousA11yViolations } from '../tests/a11y'
import { ACTIVITY_PAGE, serveActivity } from '../tests/activity'
import { studentUser, teacherUser } from '../tests/api'
import { SUBJECT, SUBJECT_PAGE, serveSubject } from '../tests/materials'
import { SIGNALS_PAGE, failSignals, serveSignals, signal, signals } from '../tests/signals'
import { RANKING_PAGE, serveRanking } from '../tests/topics'
import { renderApp } from '../tests/utils'

const text = strings.signals
const owner = { user: teacherUser }

function flags(activity?: string, topics?: string, learning?: string) {
  vi.stubEnv('VITE_TEACHER_ACTIVITY_ENABLED', activity)
  vi.stubEnv('VITE_TEACHER_TOPICS_ENABLED', topics)
  vi.stubEnv('VITE_TEACHER_SIGNALS_ENABLED', learning)
}

const flagsOn = () => flags('true', 'true', 'true')

afterEach(() => {
  vi.unstubAllEnvs()
})

/** Everything the view must say, with or without rows. */
function expectStatements() {
  expect(screen.getByText(text.experimental)).toBeVisible()
  expect(screen.getByText(text.rule)).toBeVisible()
  expect(screen.getByText(text.linking(30))).toBeVisible()
  expect(screen.getByText(text.check)).toBeVisible()
  expect(screen.getByText(text.explanations)).toBeVisible()
  for (const limit of text.limits(5)) expect(screen.getByText(limit)).toBeVisible()
  expect(screen.getByText(text.anonymity)).toBeVisible()
}

describe('TeacherSignalsPage - the owner reads', () => {
  it('lists topics with document, pages and both figures, in the order received', async () => {
    flagsOn()
    serveSignals()
    const { container } = renderApp({ route: SIGNALS_PAGE, session: owner })

    expect(await screen.findByRole('heading', { level: 1, name: text.title })).toBeVisible()
    const table = screen.getByRole('table', { name: text.caption })
    const rows = within(table).getAllByRole('row').slice(1)
    expect(rows).toHaveLength(2)
    expect(rows[0]).toHaveTextContent('Modelo relacional')
    expect(rows[0]).toHaveTextContent('unidad-1.pdf')
    expect(rows[0]).toHaveTextContent(strings.topics.ranking.pages(1, 4))
    expect(rows[0]).toHaveTextContent(strings.topics.ranking.since('05/01/2026'))
    expect(
      within(rows[0]!)
        .getAllByRole('cell')
        .map((cell) => cell.textContent),
    ).toEqual(['13', '6'])
    expect(rows[1]).toHaveTextContent('Formas normales')
    expectStatements()
    await expectNoSeriousA11yViolations(container)
  })

  it('draws no bar, score or alarm', async () => {
    flagsOn()
    serveSignals()
    const { container } = renderApp({ route: SIGNALS_PAGE, session: owner })

    await screen.findByRole('table', { name: text.caption })

    expect(container.querySelector('[data-bar], meter, progress')).toBeNull()
    expect(container.querySelector('[class*="red-"], [class*="amber-"]')).toBeNull()
    expect(screen.queryByText('v2-draft')).toBeNull()
    expect(container.textContent).not.toContain('%')
  })

  it('sends one request without any parameter', async () => {
    flagsOn()
    const state = serveSignals()
    renderApp({ route: SIGNALS_PAGE, session: owner })

    await screen.findByRole('table', { name: text.caption })

    expect(state.calls).toBe(1)
    expect(new URL(state.urls[0]!).search).toBe('')
  })

  it('shows hostile titles and file names as text', async () => {
    flagsOn()
    const hostile = '<img src=x onerror=alert(1)>'
    serveSignals(signals({ topics: [signal({ title: hostile, filename: hostile })] }))
    const { container } = renderApp({ route: SIGNALS_PAGE, session: owner })

    await screen.findByRole('table', { name: text.caption })

    expect(container.querySelector('img')).toBeNull()
    expect(screen.getAllByText(hostile).length).toBeGreaterThan(0)
  })
})

describe('TeacherSignalsPage - states', () => {
  it('says there is not enough to show, never that there are no difficulties', async () => {
    flagsOn()
    serveSignals(signals({ topics: [] }))
    renderApp({ route: SIGNALS_PAGE, session: owner })

    expect(await screen.findByText(text.notEnough)).toBeVisible()
    expect(screen.getByText(text.notEnoughNote)).toBeVisible()
    expect(text.notEnoughNote).toMatch(/no significa que no haya/i)
    expect(screen.queryByRole('table')).toBeNull()
    expectStatements()
  })

  it('says where topics come from when the subject has none', async () => {
    flagsOn()
    serveSignals(
      signals({
        topics_defined: 0,
        topics: [],
        documents_without_topics: [
          { document_id: 'd1', filename: 'apunte.pdf', reason: 'not_defined' },
          { document_id: 'd2', filename: 'notas.md', reason: 'no_pages' },
        ],
      }),
    )
    renderApp({ route: SIGNALS_PAGE, session: owner })

    expect(await screen.findByText(strings.topics.ranking.noTopics)).toBeVisible()
    expect(screen.getByText('apunte.pdf')).toBeVisible()
    expect(screen.getByText(strings.topics.ranking.reasons.no_pages)).toBeVisible()
    expectStatements()
  })

  it('says that there is no whole week yet', async () => {
    flagsOn()
    serveSignals(
      signals({
        topics: [],
        window: { start: '2026-03-30', end: '2026-03-29', granularity: 'week', weeks: 0 },
      }),
    )
    renderApp({ route: SIGNALS_PAGE, session: owner })

    expect(await screen.findByText(strings.activity.noWeeks)).toBeVisible()
    expectStatements()
  })

  it('names the documents that count from a later week, with rows on screen', async () => {
    flagsOn()
    serveSignals(
      signals({
        restarted_documents: [
          { document_id: 'd1', filename: 'cambiado.pdf', counting_from: '2026-03-30' },
        ],
      }),
    )
    renderApp({ route: SIGNALS_PAGE, session: owner })

    expect(
      await screen.findByText(strings.topics.ranking.restartedItem('cambiado.pdf', '30/03/2026')),
    ).toBeVisible()
  })

  it('shows the not found view for a 404 without server text', async () => {
    flagsOn()
    failSignals(404)
    renderApp({ route: SIGNALS_PAGE, session: owner })

    expect(await screen.findByText(strings.materials.notFound.title)).toBeVisible()
    expect(screen.queryByText('server text')).toBeNull()
  })

  it.each([500, 503])('offers to retry after a %s and then shows the list', async (status) => {
    flagsOn()
    const state = failSignals(status, 1)
    renderApp({ route: SIGNALS_PAGE, session: owner })

    const retry = await screen.findByRole('button', { name: strings.states.retry })
    expect(screen.queryByText('server text')).toBeNull()
    await userEvent.click(retry)

    expect(await screen.findByRole('table', { name: text.caption })).toBeVisible()
    expect(state.calls).toBe(2)
  })
})

describe('Learning signals - switches, roles and entry point', () => {
  it.each([
    [undefined, 'true', 'true'],
    ['true', undefined, 'true'],
    ['true', 'true', undefined],
    ['true', 'true', '1'],
  ])('has no page and no request unless all are true (%s, %s, %s)', async (a, t, s) => {
    flags(a, t, s)
    const state = serveSignals()
    renderApp({ route: SIGNALS_PAGE, session: owner })

    expect(await screen.findByText(strings.notFound.title)).toBeVisible()
    expect(state.calls).toBe(0)
  })

  it.each([
    [undefined, 'true', 'true'],
    ['true', undefined, 'true'],
    ['true', 'true', undefined],
  ])('has no link on the subject page unless all are true (%s, %s, %s)', async (a, t, s) => {
    flags(a, t, s)
    serveSubject()
    const state = serveSignals()
    renderApp({ route: SUBJECT_PAGE, session: owner })

    await screen.findByRole('heading', { level: 1 })

    expect(screen.queryByRole('link', { name: text.link })).toBeNull()
    expect(state.calls).toBe(0)
  })

  it('shows the forbidden page to a student without any request', async () => {
    flagsOn()
    const state = serveSignals()
    renderApp({ route: SIGNALS_PAGE, session: { user: studentUser } })

    expect(await screen.findByText(strings.forbidden.title)).toBeVisible()
    expect(state.calls).toBe(0)
  })

  it('is reached by keyboard from the subject page, asking only on arrival', async () => {
    flagsOn()
    serveSubject()
    const state = serveSignals()
    renderApp({ route: SUBJECT_PAGE, session: owner })
    const link = await screen.findByRole('link', { name: text.link })
    expect(link).toHaveAttribute('href', SIGNALS_PAGE)
    expect(state.calls).toBe(0)

    link.focus()
    await userEvent.keyboard('{Enter}')

    const heading = await screen.findByRole('heading', { level: 1, name: text.title })
    await waitFor(() => expect(heading).toHaveFocus())
    expect(state.calls).toBe(1)
    const crumbs = screen.getByRole('navigation', { name: strings.nav.breadcrumb })
    expect(within(crumbs).getByRole('link', { name: SUBJECT.name })).toHaveAttribute(
      'href',
      SUBJECT_PAGE,
    )
  })

  it.each([
    ['dashboard', ACTIVITY_PAGE, strings.topics.link],
    ['ranking', RANKING_PAGE, strings.topics.ranking.back],
  ])('adds nothing to the %s page', async (_, route, knownLink) => {
    flagsOn()
    serveActivity()
    serveRanking()
    const state = serveSignals()
    renderApp({ route, session: owner })

    await screen.findByRole('link', { name: knownLink })

    expect(screen.queryByRole('link', { name: text.link })).toBeNull()
    expect(state.calls).toBe(0)
  })
})

describe('Learning signals copy', () => {
  /** A score, a grade or a level of difficulty; `notEnoughNote` may only deny a conclusion. */
  const GRADED = /(?<![\p{L}])(puntaje|puntuaci|calificaci|nivel|riesgo|difícil|bajo|alto)/iu

  it('grades nothing and presents the figures as something to check', () => {
    const labels: string[] = []
    const walk = (node: unknown) => {
      if (typeof node === 'string') labels.push(node)
      else if (typeof node === 'function') {
        const built = (node as (...a: unknown[]) => unknown)(5)
        labels.push(...[built].flat().map(String))
      } else if (node && typeof node === 'object') Object.values(node).forEach(walk)
    }
    walk(text)

    expect(labels.filter((label) => GRADED.test(label))).toEqual([])
    expect(text.check).toMatch(/no son evidencia/i)
    expect(text.anonymity).toMatch(/no (son|están) anónim/i)
    const limits = text.limits(5).join(' ')
    expect(limits).toMatch(/incompleta/i)
    expect(limits).toMatch(/10 estudiantes/)
    // The rule is a count, not a share: such a topic may be hidden, not "is hidden".
    expect(limits).toMatch(/puede no mostrarse[^.]*casi todos/i)
    expect(limits).not.toMatch(/no se muestran los temas en los que casi todos/i)
    expect(limits).toMatch(/algunas negaciones[^.]*no se cuentan/i)
    expect(limits).toMatch(/otras sí pueden contarse/i)
    expect(limits).toMatch(/descartar una frase que sí expresaba una duda/i)
    expect(limits).not.toMatch(/más comunes/i)
    expect(`${text.rule} ${text.check}`).not.toMatch(/suelen indicar|indicios/i)
    expect(limits).toMatch(/600 caracteres[^.]*principio y el final/i)
    expect(`${text.rule} ${text.caption} ${text.withSignal} ${limits}`).not.toMatch(
      /dijeron no entender|no haber entendido|digan no entender/i,
    )
    expect(text.rule).toMatch(/lista fija/i)
    expect(text.rule).toMatch(/otra explicación/i)
    expect(text.rule).toMatch(/«Preguntaron».*«Usaron esas frases»/s)
    expect(text.anonymity).toMatch(/cuentas/i)
    expect(limits).toMatch(/omitir/i)
    expect(limits).toMatch(/incluir/i)
    expect(limits).toMatch(/varios temas/i)
    for (const other of [
      /respuesta que no ayud/i,
      /falt/i,
      /evaluaci/i,
      /estudiar/i,
      /escribir/i,
    ]) {
      expect(text.explanations).toMatch(other)
    }
  })
})
