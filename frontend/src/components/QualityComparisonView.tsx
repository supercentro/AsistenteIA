import { useState } from 'react'
import { useQualityComparison } from '../hooks/useRagQuality'
import {
  formatDifference,
  formatScore,
  hasComparableRuns,
  metricName,
  runLabel,
} from '../lib/qualityFormat'
import { strings } from '../lib/strings.es'
import { PANEL } from '../lib/styles'
import type { QualityComparison, QualityRun } from '../types/api'
import { EmptyState } from './EmptyState'
import { ErrorState } from './ErrorState'
import { LoadingState } from './LoadingState'
import { QualitySelect } from './QualitySelect'
import { QualityTable } from './QualityTable'

const text = strings.quality

function difference(before: number | null, after: number | null): string {
  if (before === null || after === null) return text.notScored
  return formatDifference(before, after)
}

/** A case to review can differ in the third decimal, so both values show it. */
function exact(value: number | null): string {
  return value === null ? text.notScored : value.toFixed(3).replace('.', ',')
}

function Result({ data }: { data: QualityComparison }) {
  if (data.incompatible.length > 0) {
    return (
      <div className={`${PANEL} flex flex-col gap-2`}>
        <p className="font-semibold">{text.compare.incompatible}</p>
        <ul className="list-disc pl-6">
          {data.incompatible.map((field) => (
            <li key={field}>{text.compare.fields[field] ?? field}</li>
          ))}
        </ul>
      </div>
    )
  }
  const score = (value: number | null, metric: string) =>
    value === null ? text.notScored : formatScore(value, metric)
  const otherCases = data.metrics.filter((row) => !row.same_cases)
  const covered = (scored: number | null, total: number | null) =>
    scored === null || total === null ? text.unavailable : text.compare.coverage(scored, total)
  return (
    <>
      <QualityTable
        caption={text.compare.means}
        headings={[
          text.compare.metric,
          text.compare.before,
          text.compare.after,
          text.compare.difference,
          text.compare.noise,
          text.compare.coverageBefore,
          text.compare.coverageAfter,
        ]}
        numeric={[1, 2, 3, 4, 5, 6]}
        rows={data.metrics.map((row) => ({
          key: row.metric,
          cells: [
            metricName(row.metric),
            score(row.baseline_mean, row.metric),
            score(row.run_mean, row.metric),
            difference(row.baseline_mean, row.run_mean),
            formatScore(row.noise, row.metric),
            covered(row.baseline_scored, row.baseline_total),
            covered(row.run_scored, row.run_total),
          ],
        }))}
      />
      {otherCases.length > 0 ? (
        <p className="rounded-card border border-warning-line bg-surface px-4 py-3 text-sm">
          {text.compare.otherCases(otherCases.map((row) => metricName(row.metric)))}
        </p>
      ) : null}
      {data.changes.length === 0 ? (
        <EmptyState message={text.compare.nothing} />
      ) : (
        <QualityTable
          caption={text.compare.review}
          headings={[
            text.compare.case,
            text.compare.metric,
            text.compare.before,
            text.compare.after,
          ]}
          numeric={[2, 3]}
          rows={data.changes.map((change) => ({
            key: `${change.case_id}-${change.metric}`,
            cells: [
              change.case_id,
              metricName(change.metric),
              exact(change.before),
              exact(change.after),
            ],
          }))}
        />
      )}
    </>
  )
}

/** The baseline of the newest comparable series and the newest other run of it. */
function defaults(runs: readonly QualityRun[]): { baseline: string; run: string } {
  // A series belongs to one engine. Without a comparable pair, two of an engine show why.
  const paired = (same: 'series' | 'engine') =>
    runs.find((run) => runs.some((o) => o !== run && o[same] === run[same]))
  const comparable = paired('series')
  const anchor = comparable ?? paired('engine')
  const same = comparable ? 'series' : 'engine'
  const group = runs.filter((run) => run[same] === anchor?.[same])
  // The baseline of the group is the base, however old it is; without one, the older run.
  const base = group.find((run) => run.is_baseline) ?? group[1]
  const other = group.find((run) => run !== base)
  return { baseline: base?.run_id ?? '', run: other?.run_id ?? '' }
}

function Chooser({ userId, runs }: { userId: string; runs: readonly QualityRun[] }) {
  const [chosen, setChosen] = useState(() => defaults(runs))
  const query = useQualityComparison(userId, chosen.baseline, chosen.run)
  const options = runs.map((run) => (
    <option key={run.run_id} value={run.run_id}>
      {runLabel(run)}
    </option>
  ))

  function result() {
    if (chosen.baseline === chosen.run) return <EmptyState message={text.compare.same} />
    if (query.isError) {
      return <ErrorState message={strings.errors.unknown} onRetry={() => void query.refetch()} />
    }
    if (!query.data) return <LoadingState label={text.loading} />
    return <Result data={query.data} />
  }

  return (
    <>
      <div className={`${PANEL} grid gap-3 md:grid-cols-2`}>
        <QualitySelect
          label={text.compare.baseline}
          value={chosen.baseline}
          onChange={(baseline) => setChosen({ ...chosen, baseline })}
        >
          {options}
        </QualitySelect>
        <QualitySelect
          label={text.compare.run}
          value={chosen.run}
          onChange={(run) => setChosen({ ...chosen, run })}
        >
          {options}
        </QualitySelect>
      </div>
      {result()}
    </>
  )
}

export function QualityComparisonView({
  userId,
  runs,
}: {
  userId: string
  runs: readonly QualityRun[]
}) {
  if (!hasComparableRuns(runs)) return <EmptyState message={text.summary.noComparable} />
  return <Chooser userId={userId} runs={runs} />
}
