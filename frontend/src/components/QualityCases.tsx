import { useState } from 'react'
import { useQualityRun } from '../hooks/useRagQuality'
import { formatScore, metricName, runLabel } from '../lib/qualityFormat'
import { strings } from '../lib/strings.es'
import { PANEL } from '../lib/styles'
import type { QualityCase, QualityRun, QualityRunDetail } from '../types/api'
import { EmptyState } from './EmptyState'
import { ErrorState } from './ErrorState'
import { LoadingState } from './LoadingState'
import { QualitySelect } from './QualitySelect'
import { QualityTable } from './QualityTable'

const text = strings.quality
type Filter = keyof typeof text.cases.filters

const MATCHES: Record<Filter, (entry: QualityCase) => boolean> = {
  all: () => true,
  abstention: (entry) => entry.abstention,
  // A classification is only asked for a case with an error, so a failed one counts.
  errors: (entry) => entry.error_types.length > 0 || entry.classification === 'not_classified',
  unscored: (entry) =>
    entry.metrics.some((metric) => metric.score === null && metric.withheld === null),
}

function scoreCell(entry: QualityCase, metric: string) {
  const found = entry.metrics.find((item) => item.metric === metric)
  if (found?.withheld) return <span className="text-ink-muted">{text.cases.withheld}</span>
  if (found?.score != null) return formatScore(found.score, metric)
  return (
    <span className="flex flex-col text-ink-muted">
      <span>{text.notScored}</span>
      {found?.not_scored_reason ? <span className="text-xs">{found.not_scored_reason}</span> : null}
    </span>
  )
}

function errorsCell(entry: QualityCase): string {
  if (entry.classification === 'not_performed') return text.cases.notPerformed
  if (entry.classification === 'not_classified') return text.cases.notClassified
  if (entry.error_types.length === 0) return text.cases.none
  return entry.error_types.map((type) => text.cases.errors[type] ?? type).join(', ')
}

function Cases({ run, filter }: { run: QualityRunDetail; filter: Filter }) {
  const metrics = [...new Set(run.cases.flatMap((entry) => entry.metrics.map((m) => m.metric)))]
  const shown = run.cases.filter(MATCHES[filter])
  return (
    <>
      <p role="status" className="text-sm text-ink-muted">
        {text.cases.count(shown.length, run.cases.length)}
      </p>
      <p className="text-sm text-ink-muted">{text.cases.classificationNote}</p>
      {shown.length === 0 ? (
        <EmptyState message={text.cases.empty} />
      ) : (
        <QualityTable
          caption={text.cases.table}
          hideCaption
          headings={[
            text.cases.case,
            text.cases.kind,
            text.cases.answer,
            ...metrics.map(metricName),
            text.cases.errorTypes,
          ]}
          numeric={metrics.map((_, at) => at + 3)}
          rows={shown.map((entry) => ({
            key: entry.case_id,
            cells: [
              entry.case_id,
              text.cases.kinds[entry.kind] ?? entry.kind,
              entry.abstention ? (
                <span className="rounded-control border border-warning-line px-2 py-0.5 text-xs font-semibold">
                  {text.cases.abstention}
                </span>
              ) : entry.partial_refusal ? (
                <span className="rounded-control border border-warning-line px-2 py-0.5 text-xs font-semibold">
                  {text.cases.partialRefusal}
                </span>
              ) : (
                text.cases.answered
              ),
              ...metrics.map((metric) => scoreCell(entry, metric)),
              errorsCell(entry),
            ],
          }))}
        />
      )}
    </>
  )
}

export function QualityCases({ userId, runs }: { userId: string; runs: readonly QualityRun[] }) {
  const [runId, setRunId] = useState(runs[0]?.run_id ?? '')
  const [filter, setFilter] = useState<Filter>('all')
  const query = useQualityRun(userId, runId)

  function result() {
    if (query.isError) {
      return <ErrorState message={strings.errors.unknown} onRetry={() => void query.refetch()} />
    }
    if (!query.data) return <LoadingState label={text.loading} />
    return <Cases run={query.data} filter={filter} />
  }

  return (
    <>
      <div className={`${PANEL} grid gap-3 md:grid-cols-2`}>
        <QualitySelect label={text.cases.run} value={runId} onChange={setRunId}>
          {runs.map((run) => (
            <option key={run.run_id} value={run.run_id}>
              {runLabel(run)}
            </option>
          ))}
        </QualitySelect>
        <QualitySelect
          label={text.cases.filter}
          value={filter}
          onChange={(value) => setFilter(value as Filter)}
        >
          {Object.entries(text.cases.filters).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </QualitySelect>
      </div>
      {result()}
    </>
  )
}
