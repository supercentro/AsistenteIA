import type { QualityRun } from '../types/api'
import { formatDay } from './activityFormat'
import { strings } from './strings.es'

export type Engine = QualityRun['engine']
export const ENGINES: readonly Engine[] = ['ragas', 'deepeval']

export function metricName(metric: string): string {
  return strings.quality.metrics[metric] ?? metric
}

/** A score from 0 to 1: two decimals, three for the experimental correctness. */
export function formatScore(value: number, metric: string): string {
  return value.toFixed(metric === 'deepeval.correctness' ? 3 : 2).replace('.', ',')
}

/** The change between two scores, with more digits than a score and never a signed zero. */
export function formatDifference(before: number, after: number): string {
  const rounded = Math.round((after - before) * 1000) / 1000
  const value = rounded === 0 ? 0 : rounded
  return `${value > 0 ? '+' : ''}${value.toFixed(3).replace('.', ',')}`
}

/** A whole number with a dot every three digits, also from 1.000 on. */
export function formatWhole(value: number): string {
  return String(value).replace(/\B(?=(\d{3})+(?!\d))/g, '.')
}

/** Part of the identifier, only where another run of the engine has the same date. */
export function runTag(run: QualityRun, runs: readonly QualityRun[]): string | null {
  const twin = runs.some(
    (other) =>
      other.run_id !== run.run_id && other.engine === run.engine && other.date === run.date,
  )
  return twin ? run.run_id.slice(0, 8) : null
}

/** A run named by its date. */
export function runDay(run: QualityRun, runs: readonly QualityRun[]): string {
  const tag = runTag(run, runs)
  return tag ? `${formatDay(run.date)} · ${tag}` : formatDay(run.date)
}

/** The groups of comparable runs of an engine, the oldest first. Runs come newest first. */
export function seriesOf(runs: readonly QualityRun[], engine: Engine): string[] {
  const own = runs.filter((run) => run.engine === engine).reverse()
  return [...new Set(own.map((run) => run.series))]
}

export function runLabel(run: QualityRun): string {
  return strings.quality.compare.option(
    strings.quality.engines[run.engine],
    formatDay(run.date),
    run.run_id.slice(0, 8),
  )
}

/** The baseline of an engine, or its newest run when none is marked. Runs come newest first. */
export function referenceRun(runs: readonly QualityRun[], engine: Engine): QualityRun | undefined {
  const own = runs.filter((run) => run.engine === engine)
  return own.find((run) => run.is_baseline) ?? own[0]
}

/** The status of a run, then what it must not be read without. */
export function statusLabels(assessment: QualityRun['assessment']): string[] {
  const states = strings.quality.assessment.status
  const { status, calibrated, coverage_complete: complete } = assessment
  const labels: string[] = [states[status]]
  if (complete === false && status !== 'incomplete') labels.push(states.incomplete)
  const compared = status !== 'not_comparable' && status !== 'no_reference'
  if (!calibrated && compared && status !== 'uncalibrated') labels.push(states.uncalibrated)
  return labels
}

/**
 * The runs of an engine to read next to the one with the figures: the newest day of each series and
 * every regression, so that no later run hides one. Runs come newest first.
 */
export function otherRuns(runs: readonly QualityRun[], shown: QualityRun): QualityRun[] {
  const newest = new Map<string, string>()
  return runs.filter((run) => {
    if (run.engine !== shown.engine || run.run_id === shown.run_id || run.is_baseline) return false
    if (!newest.has(run.series)) newest.set(run.series, run.date)
    return run.assessment.status === 'regression' || newest.get(run.series) === run.date
  })
}

/** What a chart point must carry, or nothing. */
export function chartNote({ assessment }: QualityRun): string | undefined {
  const notes = strings.quality.assessment.chart
  const found = [
    assessment.status === 'regression' ? notes.regression : null,
    assessment.coverage_complete === false ? notes.incomplete : null,
  ].filter(Boolean)
  return found.length ? found.join(' · ') : undefined
}

export function hasComparableRuns(runs: readonly QualityRun[]): boolean {
  return ENGINES.some((engine) => runs.filter((run) => run.engine === engine).length > 1)
}
