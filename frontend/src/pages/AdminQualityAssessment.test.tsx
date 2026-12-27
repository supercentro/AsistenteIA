import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { strings } from '../lib/strings.es'
import { expectNoSeriousA11yViolations } from '../tests/a11y'
import { API, adminUser } from '../tests/api'
import { assessment, deepevalRun, LATER_ID, qualityRun, runList } from '../tests/quality'
import { server } from '../tests/server'
import { renderApp } from '../tests/utils'

const text = strings.quality
const states = text.assessment.status

function open(list = runList()) {
  server.use(http.get(`${API}/admin/rag-quality/runs`, () => HttpResponse.json(list)))
  return renderApp({ route: '/admin/quality', session: { user: adminUser } })
}

const panel = (name: string) => screen.findByRole('region', { name })
const runsTab = async () => {
  await userEvent.click(await screen.findByRole('tab', { name: text.tabs.runs }))
}

/** A later run whose means rose while it lost an answer. */
const regressed = () =>
  deepevalRun({
    run_id: LATER_ID,
    date: '2027-01-05',
    is_baseline: false,
    answered_count: 27,
    abstention_count: 5,
    aggregates: { 'deepeval.correctness': { mean: 1, scored: 27, total: 27 } },
    assessment: assessment({
      status: 'regression',
      coverage_complete: true,
      lost_answers: ['ans-lost'],
      gained_answers: ['ans-new'],
      metrics: [
        {
          metric: 'deepeval.correctness',
          paired_cases: 26,
          reference_mean: 0.99,
          run_mean: 1,
          noise: null,
          threshold: null,
        },
      ],
    }),
  })

/** A later run that only lacks cases and scores. */
const partial = () =>
  deepevalRun({
    run_id: LATER_ID,
    date: '2027-01-05',
    is_baseline: false,
    case_count: 20,
    answered_count: 18,
    abstention_count: 2,
    assessment: assessment({
      status: 'incomplete',
      coverage_complete: false,
      missing_cases: ['ans-gone'],
      lost_scores: [{ case_id: 'ans-gap', metric: 'deepeval.correctness' }],
    }),
  })

const withLater = (later: ReturnType<typeof deepevalRun>) =>
  runList([later, deepevalRun(), qualityRun()])

describe('Assessment of the runs', () => {
  beforeEach(() => {
    vi.stubEnv('VITE_AI_QUALITY_DASHBOARD_ENABLED', 'true')
  })

  it('reads the shipped runs as reference and not calibrated, never as satisfactory', async () => {
    open()

    for (const name of ['RAGAS', 'DeepEval']) {
      const region = await panel(name)
      expect(region).toHaveTextContent(states.reference)
      expect(region).toHaveTextContent(states.uncalibrated)
    }
    expect(screen.queryByText(states.ok)).not.toBeInTheDocument()
  })

  it('shows the latest run of an engine next to its reference', async () => {
    open(withLater(regressed()))

    const region = await panel('DeepEval')

    expect(region).toHaveTextContent(text.assessment.latest('05/01/2027'))
    expect(region).toHaveTextContent(states.regression)
  })

  it('does not let a higher mean be read alone', async () => {
    open(withLater(regressed()))
    await runsTab()

    const history = screen.getByRole('table', {
      name: text.runs.history(text.metrics['deepeval.correctness'] ?? ''),
    })
    const row = within(history).getByRole('rowheader', { name: '05/01/2027' }).closest('tr')

    expect(row).toHaveTextContent('1,000')
    expect(row).toHaveTextContent('27 / 32')
    expect(row).toHaveTextContent(states.regression)
    // The chart point, drawn for the eye, carries it too.
    const chart = history.parentElement?.parentElement?.querySelector('[data-plot]')
    expect(chart).toHaveTextContent(text.assessment.chart.regression)
  })

  it('names the lost and the new answers, and the means over the same cases', async () => {
    open(withLater(regressed()))
    await runsTab()

    const region = screen.getByRole('region', { name: text.assessment.title })

    expect(region).toHaveTextContent(`${text.assessment.lostAnswers}: ans-lost`)
    expect(region).toHaveTextContent(`${text.assessment.gainedAnswers}: ans-new`)
    expect(region).toHaveTextContent('0,990 → 1,000')
    expect(region).toHaveTextContent(text.assessment.paired(26))
  })

  it('never shows a technical gap as a regression', async () => {
    open(withLater(partial()))
    await runsTab()

    const region = screen.getByRole('region', { name: text.assessment.title })

    expect(region).toHaveTextContent(states.incomplete)
    expect(region).toHaveTextContent(`${text.assessment.missingCases}: ans-gone`)
    expect(region).toHaveTextContent('ans-gap')
    expect(screen.queryByText(states.regression)).not.toBeInTheDocument()
    expect(screen.queryByText(text.assessment.lostAnswers)).not.toBeInTheDocument()
    const history = screen.getByRole('table', {
      name: text.runs.history(text.metrics['deepeval.correctness'] ?? ''),
    })
    const row = within(history).getByRole('rowheader', { name: '05/01/2027' }).closest('tr')
    expect(row).toHaveTextContent(states.incomplete)
    expect(row).toHaveTextContent('18 / 20')
  })

  it('shows both when a partial run also lost an answer', async () => {
    const later = regressed()
    later.assessment = { ...later.assessment, coverage_complete: false, missing_cases: ['x'] }
    open(withLater(later))

    const region = await panel('DeepEval')

    expect(region).toHaveTextContent(states.regression)
    expect(region).toHaveTextContent(states.incomplete)
  })

  it('names the fields of a run that is not comparable', async () => {
    const other = deepevalRun({
      run_id: LATER_ID,
      is_baseline: false,
      series: 'deepeval-b',
      assessment: assessment({ status: 'not_comparable', incompatible: ['judge_model'] }),
    })
    open(withLater(other))
    await runsTab()

    const region = screen.getByRole('region', { name: text.assessment.title })

    expect(region).toHaveTextContent(states.not_comparable)
    expect(region).toHaveTextContent(text.compare.fields['judge_model'] ?? '')
  })

  it('has no serious accessibility violation with a regression on screen', async () => {
    const view = open(withLater(regressed()))
    await runsTab()

    await expectNoSeriousA11yViolations(view.container)
  })
})

describe('Summary of the runs that are not the reference', () => {
  beforeEach(() => {
    vi.stubEnv('VITE_AI_QUALITY_DASHBOARD_ENABLED', 'true')
  })

  it('does not hide a regression behind a newer run of another series', async () => {
    const newer = deepevalRun({
      run_id: 'e'.repeat(16),
      date: '2027-02-01',
      series: 'deepeval-b',
      is_baseline: false,
      assessment: assessment({ status: 'not_comparable', incompatible: ['judge_model'] }),
    })
    open(runList([newer, regressed(), deepevalRun(), qualityRun()]))

    const region = await panel('DeepEval')

    expect(region).toHaveTextContent(text.assessment.latest('05/01/2027'))
    expect(region).toHaveTextContent(states.regression)
    expect(region).toHaveTextContent(text.assessment.latest('01/02/2027'))
  })

  it('shows a regression that another run of the same day comes before', async () => {
    const sameDay = deepevalRun({
      run_id: 'f'.repeat(16),
      date: '2027-01-05',
      is_baseline: false,
      assessment: assessment({ status: 'uncalibrated', coverage_complete: true }),
    })
    open(runList([sameDay, regressed(), deepevalRun(), qualityRun()]))

    expect(await panel('DeepEval')).toHaveTextContent(states.regression)
  })
})

describe('Gaps of the reference', () => {
  beforeEach(() => {
    vi.stubEnv('VITE_AI_QUALITY_DASHBOARD_ENABLED', 'true')
  })

  it('names them apart from the gaps of the run', async () => {
    const later = partial()
    later.assessment = {
      ...later.assessment,
      missing_cases: [],
      lost_scores: [],
      reference_missing_cases: ['ans-extra'],
      reference_unscored: [{ case_id: 'ans-blank', metric: 'deepeval.correctness' }],
    }
    open(withLater(later))
    await runsTab()

    const region = screen.getByRole('region', { name: text.assessment.title })

    expect(region).toHaveTextContent(`${text.assessment.referenceMissing}: ans-extra`)
    expect(region).toHaveTextContent(`${text.assessment.referenceUnscored}: ans-blank`)
    expect(screen.queryByText(text.assessment.missingCases)).not.toBeInTheDocument()
  })
})

describe('Why a case is missing', () => {
  beforeEach(() => {
    vi.stubEnv('VITE_AI_QUALITY_DASHBOARD_ENABLED', 'true')
  })

  it('tells apart an abstention, nothing retrieved, a failed call and no record', async () => {
    const later = deepevalRun({
      run_id: LATER_ID,
      date: '2027-01-05',
      is_baseline: false,
      assessment: assessment({
        status: 'regression',
        coverage_complete: false,
        lost_answers: ['ans-quiet', 'ans-empty'],
        missing_cases: ['ans-failed', 'ans-unknown'],
        absent_reasons: [
          { case_id: 'ans-empty', reason: 'retrieved_nothing' },
          { case_id: 'ans-failed', reason: 'answer_call_failed' },
        ],
      }),
    })
    open(withLater(later))
    await runsTab()

    const why = text.assessment.why
    const listed = await panel(text.assessment.title)

    expect(listed).toHaveTextContent(
      `${text.assessment.lostAnswers}: ans-quiet (${why.abstained}), ans-empty (${why.retrieved_nothing})`,
    )
    expect(listed).toHaveTextContent(
      `${text.assessment.missingCases}: ans-failed (${why.answer_call_failed}), ans-unknown (${why.unrecorded})`,
    )
  })

  it('names a lost answer that became a partial refusal', async () => {
    const later = deepevalRun({
      run_id: LATER_ID,
      date: '2027-01-05',
      is_baseline: false,
      assessment: assessment({
        status: 'regression',
        coverage_complete: true,
        lost_answers: ['ans-half'],
        partial_refusals: ['ans-half'],
      }),
    })
    open(withLater(later))
    await runsTab()

    expect(await panel(text.assessment.title)).toHaveTextContent(
      `${text.assessment.lostAnswers}: ans-half (${text.assessment.why.partial_refusal})`,
    )
  })
})
