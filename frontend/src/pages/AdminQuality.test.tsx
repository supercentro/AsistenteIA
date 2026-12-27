import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { strings } from '../lib/strings.es'
import { expectNoSeriousA11yViolations } from '../tests/a11y'
import { API, adminUser, handlers, studentUser, teacherUser } from '../tests/api'
import {
  comparison,
  DEEPEVAL_ID,
  deepevalRun,
  LATER_ID,
  qualityRun,
  runDetail,
  runList,
} from '../tests/quality'
import { server } from '../tests/server'
import { renderApp } from '../tests/utils'

const text = strings.quality
const BASE = `${API}/admin/rag-quality`

function serve(list = runList()): string[] {
  const seen: string[] = []
  server.use(
    http.get(`${BASE}/runs`, ({ request }) => {
      seen.push(new URL(request.url).pathname)
      return HttpResponse.json(list)
    }),
    http.get(`${BASE}/runs/:id`, ({ params }) => {
      const run = list.runs.find((entry) => entry.run_id === params.id)
      return HttpResponse.json(runDetail(run))
    }),
    http.get(`${BASE}/comparison`, ({ request }) => {
      const query = new URL(request.url).searchParams
      const incompatible = query.get('run') === LATER_ID ? [] : ['engine']
      return HttpResponse.json(
        comparison(incompatible.length ? { incompatible, metrics: [], changes: [] } : {}),
      )
    }),
  )
  return seen
}

function open() {
  return renderApp({ route: '/admin/quality', session: { user: adminUser } })
}

const tab = (name: string) => screen.getByRole('tab', { name })
const loaded = () => screen.findByRole('tab', { name: text.tabs.summary })
const later = () => deepevalRun({ run_id: LATER_ID, date: '2027-01-05', is_baseline: false })

describe('Quality screen with the interface setting off', () => {
  beforeEach(() => {
    vi.stubEnv('VITE_AI_QUALITY_DASHBOARD_ENABLED', '')
  })

  it('has no route, no link and requests nothing', async () => {
    const seen = serve()
    open()

    expect(await screen.findByRole('heading', { name: strings.notFound.title })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: strings.nav.quality })).not.toBeInTheDocument()
    expect(seen).toEqual([])
  })
})

describe('Quality screen', () => {
  beforeEach(() => {
    vi.stubEnv('VITE_AI_QUALITY_DASHBOARD_ENABLED', 'true')
    vi.stubEnv('VITE_LLM_USAGE_DASHBOARD_ENABLED', 'true')
  })

  it('is offered next to the usage screen, under the administration heading', async () => {
    serve()
    const { currentLocation } = renderApp({ route: '/admin', session: { user: adminUser } })
    const banner = within(await screen.findByRole('banner'))

    expect(banner.getAllByRole('link').map((link) => link.textContent)).toEqual([
      strings.nav.usage,
      strings.nav.quality,
    ])
    expect(banner.getByText(strings.nav.administration)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: strings.admin.toQuality })).toBeInTheDocument()
    await userEvent.click(banner.getByRole('link', { name: strings.nav.quality }))

    expect(await screen.findByRole('heading', { level: 1, name: text.title })).toBeInTheDocument()
    expect(currentLocation()).toBe('/admin/quality')
  })

  it.each([
    ['student', studentUser],
    ['teacher', teacherUser],
  ] as const)('is neither offered nor opened to a %s', async (_role, user) => {
    const seen = serve()
    server.use(handlers.subjects([]))
    renderApp({ route: '/admin/quality', session: { user } })

    expect(
      await screen.findByRole('heading', { name: strings.forbidden.title }),
    ).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: strings.nav.quality })).not.toBeInTheDocument()
    expect(seen).toEqual([])
  })

  it('summarises the stored runs with their limits', async () => {
    serve()
    const { container } = open()
    await loaded()
    const panel = within(screen.getByRole('tabpanel'))

    expect(panel.getByText(text.summary.experimentalTitle)).toBeInTheDocument()
    expect(panel.getByText('28 / 32')).toBeInTheDocument()
    expect(panel.getByText(text.summary.abstentionShare('12,5 %'))).toBeInTheDocument()
    const ragas = within(screen.getByRole('region', { name: 'RAGAS' }))
    expect(ragas.getByText('0,98')).toBeInTheDocument()
    expect(ragas.getByText('0,62')).toBeInTheDocument()
    expect(ragas.getByText('0,94')).toBeInTheDocument()
    expect(ragas.getByText(text.baseline)).toBeInTheDocument()
    const deepeval = within(screen.getByRole('region', { name: 'DeepEval' }))
    expect(deepeval.getByText('0,989')).toBeInTheDocument()
    expect(deepeval.getByText(text.goLimited)).toBeInTheDocument()
    expect(deepeval.getByText('12/12')).toBeInTheDocument()
    expect(deepeval.getByText('29/32')).toBeInTheDocument()
    expect(deepeval.getByText(text.summary.includesAbstentions)).toBeInTheDocument()
    expect(panel.getByText(text.summary.noComparable)).toBeInTheDocument()
    const consumption = within(panel.getByRole('table', { name: text.summary.consumption }))
    expect(consumption.getByText('124.341')).toBeInTheDocument()
    expect(consumption.getAllByText(text.unavailable)).toHaveLength(2)
    await expectNoSeriousA11yViolations(container)
  })

  it('says the figures differ when the baselines disagree, and counts unreadable results', async () => {
    serve(runList([deepevalRun({ abstention_count: 5, answered_count: 27 }), qualityRun()], 1))
    open()
    await loaded()

    expect(screen.getAllByText(text.summary.varies)).toHaveLength(2)
    expect(screen.getByText(text.unreadable(1))).toBeInTheDocument()
  })

  it('moves between tabs with the arrow keys and keeps the tab in the address', async () => {
    serve()
    const { currentLocation } = open()
    await loaded()

    tab(text.tabs.summary).focus()
    await userEvent.keyboard('{ArrowRight}')

    expect(tab(text.tabs.runs)).toHaveAttribute('aria-selected', 'true')
    expect(tab(text.tabs.runs)).toHaveFocus()
    expect(currentLocation()).toBe('/admin/quality?tab=runs')
    await userEvent.keyboard('{End}')
    expect(tab(text.tabs.cases)).toHaveFocus()
    await userEvent.keyboard('{ArrowRight}')
    expect(tab(text.tabs.summary)).toHaveFocus()
  })

  it('lists the runs and the history of each metric as tables', async () => {
    serve()
    open()
    await loaded()
    await userEvent.click(tab(text.tabs.runs))

    const runs = within(screen.getByRole('table', { name: text.runs.table }))
    expect(runs.getByText('24/12/2026')).toBeInTheDocument()
    const history = within(
      screen.getByRole('table', { name: text.runs.history(text.metrics['deepeval.correctness']!) }),
    )
    expect(history.getAllByRole('row')).toHaveLength(2)
  })

  it('keeps runs that cannot be compared in separate histories', async () => {
    const other = deepevalRun({
      run_id: LATER_ID,
      date: '2027-01-05',
      is_baseline: false,
      series: 'deepeval-b',
    })
    serve(runList([other, deepevalRun(), qualityRun()]))
    open()
    await loaded()
    await userEvent.click(tab(text.tabs.runs))

    const metric = text.metrics['deepeval.correctness']!
    for (const [at, day] of [
      [1, '24/12/2026'],
      [2, '05/01/2027'],
    ] as const) {
      const table = screen.getByRole('table', { name: text.runs.seriesHistory(metric, at, 2) })
      expect(within(table).getAllByRole('row')).toHaveLength(2)
      expect(within(table).getByRole('rowheader', { name: day })).toBeInTheDocument()
    }
    expect(screen.queryByRole('table', { name: text.runs.history(metric) })).not.toBeInTheDocument()
    // RAGAS has one series, so it is not numbered.
    expect(
      screen.getByRole('table', { name: text.runs.history(text.metrics['ragas.faithfulness']!) }),
    ).toBeInTheDocument()
    expect(screen.getByText(text.runs.seriesNote)).toBeInTheDocument()
    const runs = within(screen.getByRole('table', { name: text.runs.table }))
    expect(runs.getByRole('columnheader', { name: text.runs.series })).toBeInTheDocument()
    expect(runs.getByText('2 de 2')).toBeInTheDocument()
  })

  it('says nothing about series while each engine has one', async () => {
    serve()
    open()
    await loaded()
    await userEvent.click(tab(text.tabs.runs))

    expect(screen.queryByText(text.runs.seriesNote)).not.toBeInTheDocument()
    expect(screen.queryByRole('columnheader', { name: text.runs.series })).not.toBeInTheDocument()
  })

  it('tells apart two runs of an engine on the same date', async () => {
    const twin = deepevalRun({ run_id: LATER_ID, is_baseline: false })
    serve(runList([twin, deepevalRun(), qualityRun()]))
    open()
    await loaded()

    const names = ['24/12/2026 · cccccccc', '24/12/2026 · b2b79dac']
    const consumption = within(screen.getByRole('table', { name: text.summary.consumption }))
    for (const name of names) expect(consumption.getByText(name)).toBeInTheDocument()
    expect(consumption.getByText('22/12/2026')).toBeInTheDocument()
    await userEvent.click(tab(text.tabs.runs))
    const history = within(
      screen.getByRole('table', { name: text.runs.history(text.metrics['deepeval.correctness']!) }),
    )
    for (const name of names) {
      expect(history.getByRole('rowheader', { name })).toBeInTheDocument()
    }
  })

  it('shows what each compared mean covers and warns when the cases differ', async () => {
    serve(runList([later(), deepevalRun(), qualityRun()]))
    open()
    await loaded()
    await userEvent.click(tab(text.tabs.comparison))

    const means = within(await screen.findByRole('table', { name: text.compare.means }))
    expect(means.getByText('28 de 28')).toBeInTheDocument()
    expect(means.getByText('27 de 28')).toBeInTheDocument()
    expect(
      screen.getByText(text.compare.otherCases([text.metrics['deepeval.correctness']!])),
    ).toBeInTheDocument()
  })

  it('does not warn when both means cover the same cases', async () => {
    serve(runList([later(), deepevalRun(), qualityRun()]))
    const [metric] = comparison().metrics
    server.use(
      http.get(`${BASE}/comparison`, () =>
        HttpResponse.json(comparison({ metrics: [{ ...metric!, same_cases: true }] })),
      ),
    )
    open()
    await loaded()
    await userEvent.click(tab(text.tabs.comparison))

    await screen.findByRole('table', { name: text.compare.means })
    expect(screen.queryByText(/mismos casos/)).not.toBeInTheDocument()
  })

  it('starts the comparison on two runs that can be compared', async () => {
    const newest = deepevalRun({
      run_id: 'd'.repeat(16),
      date: '2027-02-01',
      is_baseline: false,
      series: 'deepeval-b',
    })
    serve(runList([newest, later(), deepevalRun(), qualityRun()]))
    open()
    await loaded()
    await userEvent.click(tab(text.tabs.comparison))

    expect(screen.getByRole('combobox', { name: text.compare.baseline })).toHaveValue(DEEPEVAL_ID)
    expect(screen.getByRole('combobox', { name: text.compare.run })).toHaveValue(LATER_ID)
  })

  it('takes the baseline as the base even when it is the newest run', async () => {
    const moved = deepevalRun({ run_id: LATER_ID, date: '2027-01-05' })
    serve(runList([moved, deepevalRun({ is_baseline: false }), qualityRun()]))
    open()
    await loaded()
    await userEvent.click(tab(text.tabs.comparison))

    expect(screen.getByRole('combobox', { name: text.compare.baseline })).toHaveValue(LATER_ID)
    expect(screen.getByRole('combobox', { name: text.compare.run })).toHaveValue(DEEPEVAL_ID)
  })

  it('has nothing to compare with one run per engine', async () => {
    serve()
    open()
    await loaded()
    await userEvent.click(tab(text.tabs.comparison))

    expect(screen.getByText(text.summary.noComparable)).toBeInTheDocument()
    expect(screen.queryByRole('combobox', { name: text.compare.run })).not.toBeInTheDocument()
  })

  it('compares two runs of an engine and names why others cannot be compared', async () => {
    serve(runList([later(), deepevalRun(), qualityRun()]))
    open()
    await loaded()
    await userEvent.click(tab(text.tabs.comparison))

    const review = within(await screen.findByRole('table', { name: text.compare.review }))
    expect(review.getByText('ans-ok')).toBeInTheDocument()
    expect(review.getByText(text.notScored)).toBeInTheDocument()

    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: text.compare.run }),
      qualityRun().run_id,
    )
    expect(await screen.findByText(text.compare.incompatible)).toBeInTheDocument()
    expect(screen.getByText(text.compare.fields.engine!)).toBeInTheDocument()
    expect(screen.queryByRole('table', { name: text.compare.review })).not.toBeInTheDocument()
  })

  it('marks a partial refusal apart from answers and abstentions, with its score', async () => {
    const detail = runDetail(deepevalRun())
    const [first, ...rest] = detail.cases
    serve()
    server.use(
      http.get(`${BASE}/runs/${DEEPEVAL_ID}`, () =>
        HttpResponse.json({ ...detail, cases: [{ ...first!, partial_refusal: true }, ...rest] }),
      ),
    )
    open()
    await loaded()
    await userEvent.click(tab(text.tabs.cases))
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: text.cases.run }),
      DEEPEVAL_ID,
    )

    const row = (await screen.findByRole('rowheader', { name: 'ans-ok' })).closest('tr')!
    expect(row).toHaveTextContent(text.cases.partialRefusal)
    expect(row).not.toHaveTextContent(text.cases.answered)
  })

  it('shows the cases, withholds abstention scores and filters them', async () => {
    serve()
    open()
    await loaded()
    await userEvent.click(tab(text.tabs.cases))
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: text.cases.run }),
      DEEPEVAL_ID,
    )

    const table = () => within(screen.getByRole('table', { name: text.cases.table }))
    expect(await screen.findByRole('rowheader', { name: 'ans-abs' })).toBeInTheDocument()
    expect(table().getByText(text.cases.withheld)).toBeInTheDocument()
    expect(table().getByText(text.cases.errors.wrong_abstention!)).toBeInTheDocument()
    expect(table().getByText('judge failed')).toBeInTheDocument()

    const filter = screen.getByRole('combobox', { name: text.cases.filter })
    expect(table().getByText(text.cases.notClassified)).toBeInTheDocument()
    for (const [value, ...ids] of [
      ['abstention', 'ans-abs'],
      ['errors', 'ans-abs', 'follow-gap'],
      ['unscored', 'follow-gap'],
    ] as const) {
      await userEvent.selectOptions(filter, value)
      expect(
        table()
          .getAllByRole('rowheader')
          .map((row) => row.textContent),
      ).toEqual(ids)
      expect(screen.getByRole('status')).toHaveTextContent(text.cases.count(ids.length, 3))
    }
  })

  it('never says «no error» for a run whose engine classifies none', async () => {
    const detail = runDetail(qualityRun())
    serve()
    server.use(
      http.get(`${BASE}/runs/${qualityRun().run_id}`, () =>
        HttpResponse.json({
          ...detail,
          cases: detail.cases.map((c) => ({
            ...c,
            error_types: [],
            classification: 'not_performed',
          })),
        }),
      ),
    )
    open()
    await loaded()
    await userEvent.click(tab(text.tabs.cases))
    await userEvent.selectOptions(
      screen.getByRole('combobox', { name: text.cases.run }),
      qualityRun().run_id,
    )

    expect(await screen.findAllByText(text.cases.notPerformed)).toHaveLength(3)
    expect(screen.queryByText(text.cases.none)).not.toBeInTheDocument()
  })

  it('shows the consumption of every run', async () => {
    serve(runList([later(), deepevalRun(), qualityRun()]))
    open()
    await loaded()

    const table = screen.getByRole('table', { name: text.summary.consumption })
    expect(within(table).getAllByRole('row')).toHaveLength(4)
  })

  it.each([
    [404, text.notEnabled],
    [500, strings.states.retry],
  ])('handles a %i answer', async (status, shown) => {
    server.use(http.get(`${BASE}/runs`, () => new HttpResponse(null, { status })))
    open()

    expect(await screen.findByText(shown)).toBeInTheDocument()
  })

  it('shows an empty state without runs', async () => {
    serve(runList([]))
    open()

    expect(await screen.findByText(text.noRuns)).toBeInTheDocument()
  })

  it('refuses a stored 403 with the not allowed view', async () => {
    server.use(
      http.get(`${BASE}/runs`, () =>
        HttpResponse.json({ code: 'FORBIDDEN', message: 'no' }, { status: 403 }),
      ),
    )
    open()

    expect(
      await screen.findByRole('heading', { name: strings.forbidden.title }),
    ).toBeInTheDocument()
  })
})
