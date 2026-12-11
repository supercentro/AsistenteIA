import type { components } from '../types/api.generated.ts'

type LlmUsageResponse = components['schemas']['LlmUsageResponse']
type UsageTotals = components['schemas']['UsageTotals']

const figures = (changes: Partial<UsageTotals> = {}): UsageTotals => ({
  calls: 4,
  failures: 1,
  errors: { blocked: 0, empty: 0, timeout: 1, provider_error: 0 },
  retries: 2,
  calls_without_attempts: 1,
  input_tokens: 3000,
  output_tokens: 900,
  calls_without_tokens: 1,
  estimated_cost_usd: 0.0096,
  calls_without_cost: 2,
  latency_avg_ms: 420,
  latency_max_ms: 900,
  ...changes,
})

/** Fictitious figures: the first day has an unknown cost, the second a known one. */
export function usage(changes: Partial<LlmUsageResponse> = {}): LlmUsageResponse {
  const unknown = figures({ estimated_cost_usd: null, calls: 1, calls_without_cost: 1 })
  return {
    first_day: '2026-11-11',
    last_day: '2026-12-10',
    model: null,
    retention_days: 90,
    recording: true,
    models: ['m1', 'm2'],
    fake_model_calls: 1,
    totals: figures(),
    days: [
      { day: '2026-12-09', ...unknown },
      { day: '2026-12-10', ...figures() },
    ],
    rows: [
      { day: '2026-12-09', model: 'm2', backend: 'gemini', ...unknown },
      { day: '2026-12-10', model: 'm1', backend: 'gemini', ...figures() },
    ],
    budget: {
      day: '2026-12-10',
      requests_today: 12,
      requests_today_uncounted: 0,
      daily_requests_limit: 10,
      daily_status: 'passed',
      month_start: '2026-12-01',
      month_cost_usd: 0.0096,
      month_calls_without_cost: 1,
      monthly_cost_limit_usd: 5,
      monthly_status: 'cannot_be_checked',
    },
    ...changes,
  }
}

export function emptyUsage(): LlmUsageResponse {
  const none = figures({
    calls: 0,
    failures: 0,
    errors: { blocked: 0, empty: 0, timeout: 0, provider_error: 0 },
    retries: null,
    calls_without_attempts: 0,
    input_tokens: null,
    output_tokens: null,
    calls_without_tokens: 0,
    estimated_cost_usd: null,
    calls_without_cost: 0,
    latency_avg_ms: null,
    latency_max_ms: null,
  })
  return usage({ totals: none, days: [], rows: [], models: [], fake_model_calls: 0 })
}
