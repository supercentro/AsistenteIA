import type { components } from '../types/api.generated.ts'

type Schemas = components['schemas']

export const RAGAS_ID = '50d6ba84c3db1842'
export const DEEPEVAL_ID = 'b2b79dac2a9efc7b'
export const LATER_ID = 'c'.repeat(16)

const mean = (value: number) => ({ mean: value, scored: 28, total: 28 })

/** The assessment of a reference run with nothing calibrated, as the shipped runs read. */
export function assessment(changes: Partial<Schemas['Assessment']> = {}): Schemas['Assessment'] {
  return {
    status: 'reference',
    reference_run_id: RAGAS_ID,
    calibrated: false,
    coverage_complete: null,
    incompatible: [],
    lost_answers: [],
    partial_refusals: [],
    gained_answers: [],
    missing_cases: [],
    absent_reasons: [],
    lost_scores: [],
    reference_missing_cases: [],
    reference_unscored: [],
    review_cases: [],
    metrics: [],
    ...changes,
  }
}

export function qualityRun(changes: Partial<Schemas['RunSummary']> = {}): Schemas['RunSummary'] {
  return {
    run_id: RAGAS_ID,
    date: '2026-12-22',
    revision: 'de8f60a',
    engine: 'ragas',
    engine_version: '0.4.4',
    judge_model: 'model-a',
    generator_model: 'model-a',
    endpoint: 'provider',
    trial_passed: null,
    golden_set: { version: 'v0.2-draft', digest: 'g' },
    references: { version: 'v0.2-refs-3', digest: 'r' },
    series: 'ragas-a',
    is_baseline: true,
    decision: null,
    requests: 160,
    judge_tokens: { input: 124341, output: 18857 },
    retries: 0,
    generation_latency_ms: null,
    controls: null,
    label_agreement: null,
    aggregates: {
      'ragas.faithfulness': mean(0.9821428571428571),
      'ragas.answer_relevancy': mean(0.617887005618767),
      'ragas.reference_coverage': mean(0.9392857142857143),
    },
    case_count: 32,
    answered_count: 28,
    abstention_count: 4,
    not_scored_count: 0,
    assessment: assessment(),
    ...changes,
  }
}

export function deepevalRun(changes: Partial<Schemas['RunSummary']> = {}): Schemas['RunSummary'] {
  return qualityRun({
    run_id: DEEPEVAL_ID,
    assessment: assessment({ reference_run_id: DEEPEVAL_ID }),
    date: '2026-12-24',
    engine: 'deepeval',
    engine_version: '4.3.7',
    series: 'deepeval-a',
    trial_passed: true,
    decision: 'go_limited',
    requests: 91,
    judge_tokens: { input: 67066, output: 4664 },
    retries: 2,
    controls: { detected: 12, total: 12 },
    label_agreement: { agreed: 29, total: 32, labels_origin: 'ai_assisted' },
    aggregates: { 'deepeval.correctness': mean(0.9892857142857142) },
    ...changes,
  })
}

export function runList(
  runs: Schemas['RunSummary'][] = [deepevalRun(), qualityRun()],
  unreadable = 0,
): Schemas['RunList'] {
  return { runs, unreadable_count: unreadable }
}

export function runDetail(run = deepevalRun()): Schemas['RunDetail'] {
  const metric = (score: number | null, extra: Partial<Schemas['CaseMetric']> = {}) => ({
    metric: run.engine === 'ragas' ? 'ragas.faithfulness' : 'deepeval.correctness',
    score,
    not_scored_reason: null,
    withheld: null,
    ...extra,
  })
  return {
    ...run,
    metric_settings: { temperature: 0.01 },
    cases: [
      {
        case_id: 'ans-ok',
        kind: 'answerable',
        abstention: false,
        partial_refusal: false,
        error_types: [],
        classification: 'recorded' as const,
        metrics: [metric(1)],
      },
      {
        case_id: 'ans-abs',
        kind: 'answerable',
        abstention: true,
        partial_refusal: false,
        error_types: ['wrong_abstention'],
        classification: 'recorded' as const,
        metrics: [metric(null, { withheld: 'abstention' })],
      },
      {
        case_id: 'follow-gap',
        kind: 'follow_up',
        abstention: false,
        partial_refusal: false,
        error_types: [],
        classification: 'not_classified' as const,
        metrics: [metric(null, { not_scored_reason: 'judge failed' })],
      },
    ],
  }
}

export function comparison(
  changes: Partial<Schemas['RunComparison']> = {},
): Schemas['RunComparison'] {
  return {
    baseline_run_id: DEEPEVAL_ID,
    run_id: LATER_ID,
    incompatible: [],
    metrics: [
      {
        metric: 'deepeval.correctness',
        baseline_mean: 0.989,
        run_mean: 0.9,
        noise: 0,
        baseline_scored: 28,
        baseline_total: 28,
        run_scored: 27,
        run_total: 28,
        same_cases: false,
      },
    ],
    changes: [{ case_id: 'ans-ok', metric: 'deepeval.correctness', before: 1, after: null }],
    ...changes,
  }
}
