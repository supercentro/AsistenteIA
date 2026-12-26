import { chartNote, ENGINES, formatScore, metricName, runDay, seriesOf } from '../lib/qualityFormat'
import { strings } from '../lib/strings.es'
import { PANEL } from '../lib/styles'
import type { QualityRun } from '../types/api'
import { ColumnChart } from './ColumnChart'
import { QualityAssessmentList, QualityStatus } from './QualityAssessment'
import { QualityTable } from './QualityTable'

const text = strings.quality

interface HistoryProps {
  title: string
  metric: string
  /** Comparable runs only. */
  runs: readonly QualityRun[]
  all: readonly QualityRun[]
}

/** The runs of one metric over time, oldest first: a chart from 768 px and always the table. */
function History({ title, metric, runs, all }: HistoryProps) {
  const oldestFirst = [...runs].reverse()
  const format = (value: number) => formatScore(value, metric)
  return (
    <div className={`${PANEL} flex flex-col gap-3`}>
      <div className="hidden md:block">
        <ColumnChart
          title={title}
          series={[{ label: metricName(metric), tone: 'accent' }]}
          rows={oldestFirst.map((run) => ({
            key: run.run_id,
            label: runDay(run, all),
            values: [run.aggregates[metric]?.mean ?? null],
            note: chartNote(run),
          }))}
          unknown={text.notScored}
          format={format}
          scale={1}
        />
      </div>
      <QualityTable
        caption={title}
        hideCaption="wide"
        headings={[
          text.columns.date,
          text.assessment.column,
          text.runs.mean,
          text.runs.coverage,
          text.assessment.answered,
          text.assessment.missing,
        ]}
        numeric={[2, 3, 4, 5]}
        rows={oldestFirst.map((run) => {
          const figure = run.aggregates[metric]
          return {
            key: run.run_id,
            cells: [
              runDay(run, all),
              <QualityStatus key="status" run={run} />,
              figure?.mean == null ? text.notScored : format(figure.mean),
              figure ? text.summary.scored(figure.scored, figure.total) : text.unavailable,
              `${run.answered_count} / ${run.case_count}`,
              run.assessment.missing_cases.length,
            ],
          }
        })}
      />
    </div>
  )
}

export function QualityRuns({ runs }: { runs: readonly QualityRun[] }) {
  const series = { ragas: seriesOf(runs, 'ragas'), deepeval: seriesOf(runs, 'deepeval') }
  const split = ENGINES.some((engine) => series[engine].length > 1)
  const seriesCell = (run: QualityRun) =>
    text.runs.seriesOf(series[run.engine].indexOf(run.series) + 1, series[run.engine].length)
  const headings = [
    text.columns.date,
    text.columns.engine,
    text.assessment.column,
    ...(split ? [text.runs.series] : []),
    text.runs.version,
    text.runs.judge,
    text.runs.revision,
    text.runs.answered,
    text.runs.abstentions,
    text.runs.unscored,
  ]
  return (
    <>
      <QualityTable
        caption={text.runs.table}
        headings={headings}
        // The three counts are the last columns.
        numeric={[3, 2, 1].map((fromEnd) => headings.length - fromEnd)}
        rows={runs.map((run) => ({
          key: run.run_id,
          cells: [
            runDay(run, runs),
            <span key="engine" className="flex flex-wrap items-center gap-2">
              {text.engines[run.engine]}
              {run.is_baseline ? (
                <span className="rounded-control bg-accent-soft px-2 py-0.5 text-xs font-semibold text-accent">
                  {text.baseline}
                </span>
              ) : null}
            </span>,
            <QualityStatus key="status" run={run} />,
            ...(split ? [seriesCell(run)] : []),
            run.engine_version,
            run.judge_model,
            run.revision,
            `${run.answered_count} / ${run.case_count}`,
            run.abstention_count,
            run.not_scored_count,
          ],
        }))}
      />
      {split ? <p className="text-sm text-ink-muted">{text.runs.seriesNote}</p> : null}
      <QualityAssessmentList runs={runs} />
      {/* One column: two cut the status and the counts off a history table. */}
      <div className="grid gap-4">
        {ENGINES.flatMap((engine) =>
          series[engine].flatMap((id, at) => {
            const own = runs.filter((run) => run.engine === engine && run.series === id)
            const metrics = [...new Set(own.flatMap((run) => Object.keys(run.aggregates)))]
            const total = series[engine].length
            return metrics.map((metric) => (
              <History
                key={`${id}-${metric}`}
                title={
                  total > 1
                    ? text.runs.seriesHistory(metricName(metric), at + 1, total)
                    : text.runs.history(metricName(metric))
                }
                metric={metric}
                runs={own}
                all={runs}
              />
            ))
          }),
        )}
      </div>
    </>
  )
}
