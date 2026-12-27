import { formatScore, metricName, runDay, statusLabels } from '../lib/qualityFormat'
import { strings } from '../lib/strings.es'
import { PANEL } from '../lib/styles'
import type { QualityRun } from '../types/api'

const text = strings.quality

/** The assessment of a run in words; a warning also has its own border, never only a colour. */
export function QualityStatus({ run }: { run: QualityRun }) {
  const { status, coverage_complete: complete } = run.assessment
  const warning = status === 'regression' || status === 'review' || complete === false
  return (
    <span className="inline-flex flex-wrap items-center gap-1.5">
      {statusLabels(run.assessment).map((label, at) => (
        <span
          key={label}
          className={`rounded-control border px-2 py-0.5 text-xs font-semibold ${
            at === 0 && warning ? 'border-warning-line' : 'border-line'
          }`}
        >
          {label}
        </span>
      ))}
    </span>
  )
}

function reasons({ assessment }: QualityRun): string[] {
  const labels = text.assessment
  const listed = (label: string, items: readonly string[]) =>
    items.length ? [`${label}: ${items.join(', ')}`] : []
  const score = (value: number | null, metric: string) =>
    value === null ? text.notScored : formatScore(value, metric)
  const why = new Map(assessment.absent_reasons.map((entry) => [entry.case_id, entry.reason]))
  const partial = new Set(assessment.partial_refusals)
  const explained = (items: readonly string[], otherwise: 'abstained' | 'unrecorded') =>
    items.map((id) => {
      const reason = partial.has(id) ? 'partial_refusal' : (why.get(id) ?? otherwise)
      return `${id} (${labels.why[reason]})`
    })
  return [
    ...listed(labels.lostAnswers, explained(assessment.lost_answers, 'abstained')),
    ...listed(labels.gainedAnswers, assessment.gained_answers),
    ...listed(labels.missingCases, explained(assessment.missing_cases, 'unrecorded')),
    ...listed(
      labels.lostScores,
      assessment.lost_scores.map((gap) => `${gap.case_id} (${metricName(gap.metric)})`),
    ),
    ...listed(labels.referenceMissing, assessment.reference_missing_cases),
    ...listed(
      labels.referenceUnscored,
      assessment.reference_unscored.map((gap) => `${gap.case_id} (${metricName(gap.metric)})`),
    ),
    ...listed(
      labels.drops,
      assessment.review_cases.map((drop) => `${drop.case_id} (${metricName(drop.metric)})`),
    ),
    ...listed(
      labels.incompatible,
      assessment.incompatible.map((field) => text.compare.fields[field] ?? field),
    ),
    ...assessment.metrics.map(
      (row) =>
        `${metricName(row.metric)}: ${score(row.reference_mean, row.metric)} → ` +
        `${score(row.run_mean, row.metric)} · ${labels.paired(row.paired_cases)}`,
    ),
  ]
}

/** Every run that is not a reference, with what its status comes from. */
export function QualityAssessmentList({ runs }: { runs: readonly QualityRun[] }) {
  const assessed = runs.filter((run) => run.assessment.status !== 'reference')
  if (assessed.length === 0) return null
  return (
    <section aria-labelledby="quality-assessment" className={`${PANEL} flex flex-col gap-3 px-5`}>
      <h2 id="quality-assessment" className="text-lg font-semibold">
        {text.assessment.title}
      </h2>
      <p className="text-sm text-ink-muted">{text.assessment.note}</p>
      {assessed.map((run) => (
        <div key={run.run_id} className="flex flex-col gap-1 border-t border-line pt-3">
          <h3 className="flex flex-wrap items-center gap-2 font-semibold">
            {`${text.engines[run.engine]} · ${runDay(run, runs)}`}
            <QualityStatus run={run} />
          </h3>
          <ul className="list-disc pl-6 text-sm break-words">
            {reasons(run).map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
        </div>
      ))}
    </section>
  )
}
