import { barWidth, formatDay, formatShare } from '../lib/activityFormat'
import {
  ENGINES,
  formatScore,
  formatWhole,
  hasComparableRuns,
  metricName,
  otherRuns,
  referenceRun,
  runDay,
  runTag,
} from '../lib/qualityFormat'
import { strings } from '../lib/strings.es'
import { PANEL } from '../lib/styles'
import type { QualityRun } from '../types/api'
import { Icon, type IconName } from './icons'
import { QualityStatus } from './QualityAssessment'
import { QualityTable } from './QualityTable'

const text = strings.quality

interface StatProps {
  label: string
  icon: IconName
  value: string
  note: string
  tone?: 'accent' | 'warning'
}

function Stat({ label, icon, value, note, tone = 'accent' }: StatProps) {
  return (
    <div className={`${PANEL} flex flex-col px-5 py-3`}>
      <dt className="flex items-center justify-between gap-2 text-sm font-semibold text-ink-muted">
        {label}
        <span className={tone === 'warning' ? 'text-warning-line' : 'text-accent'}>
          <Icon name={icon} />
        </span>
      </dt>
      <dd className="text-2xl leading-tight font-bold">{value}</dd>
      <dd className="text-sm text-ink-muted">{note}</dd>
    </div>
  )
}

/** The figures that describe the evaluated set, taken from the reference run of each engine. */
function SetStats({ runs, total }: { runs: readonly QualityRun[]; total: number }) {
  const [first] = runs
  if (!first) return null
  const shown =
    (keys: readonly ('case_count' | 'answered_count' | 'abstention_count')[]) =>
    (value: string, note: string) =>
      runs.every((run) => keys.every((key) => run[key] === first[key]))
        ? { value, note }
        : { value: text.summary.varies, note: text.summary.variesNote }
  const baselines = runs.filter((run) => run.is_baseline).length
  return (
    <dl className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,13rem),1fr))] gap-4">
      <Stat
        label={text.summary.cases}
        icon="file"
        {...shown(['case_count'])(String(first.case_count), text.summary.casesNote)}
      />
      <Stat
        label={text.summary.answered}
        icon="check"
        {...shown(['case_count', 'answered_count'])(
          `${first.answered_count} / ${first.case_count}`,
          text.summary.answeredNote,
        )}
      />
      <Stat
        label={text.summary.abstentions}
        icon="clock"
        tone="warning"
        {...shown(['case_count', 'abstention_count'])(
          String(first.abstention_count),
          text.summary.abstentionShare(
            formatShare(first.abstention_count / Math.max(1, first.case_count)),
          ),
        )}
      />
      <Stat
        label={text.summary.runs}
        icon="activity"
        value={String(total)}
        note={
          baselines === runs.length ? text.summary.onePerEngine : text.summary.baselines(baselines)
        }
      />
    </dl>
  )
}

function Metric({ run, metric, main }: { run: QualityRun; metric: string; main: boolean }) {
  const figure = run.aggregates[metric]
  const note = text.metricNotes[metric]
  return (
    <div className="flex flex-col gap-1">
      <dt className="flex items-baseline justify-between gap-3">
        <span className="font-semibold">{metricName(metric)}</span>
        <span className="text-lg font-bold tabular-nums">
          {figure?.mean == null ? text.notScored : formatScore(figure.mean, metric)}
        </span>
      </dt>
      <dd className="flex flex-col gap-1">
        <span aria-hidden="true" className="block h-2.5 w-full overflow-hidden rounded-sm bg-line">
          <span
            data-bar
            className={`block h-full ${main ? 'bg-accent' : 'bg-accent/65'}`}
            style={{ width: barWidth(figure?.mean ?? 0, 1) }}
          />
        </span>
        <span className="text-sm text-ink-muted">
          {note}
          {figure && figure.scored < figure.total
            ? ` · ${text.summary.scored(figure.scored, figure.total)}`
            : null}
        </span>
      </dd>
    </div>
  )
}

function Fact({ label, value, note }: { label: string; value: string; note: string }) {
  return (
    <div className="flex flex-col gap-1 rounded-control border border-line bg-canvas px-3 py-2">
      <dt className="text-sm text-ink-muted">{label}</dt>
      <dd className="text-2xl leading-tight font-bold tabular-nums">{value}</dd>
      <dd className="text-xs text-ink-muted">{note}</dd>
    </div>
  )
}

function EnginePanel({
  run,
  others,
  tag,
}: {
  run: QualityRun
  /** Later or other runs of the engine, each with its own status. */
  others: readonly QualityRun[]
  tag: string | null
}) {
  const id = `engine-${run.engine}`
  const chip = run.decision === 'go_limited' ? text.goLimited : run.is_baseline && text.baseline
  const metrics = Object.keys(run.aggregates).sort(
    // The order of the mockup, which the file does not guarantee.
    (a, b) => Object.keys(text.metrics).indexOf(a) - Object.keys(text.metrics).indexOf(b),
  )
  return (
    <section aria-labelledby={id} className={`${PANEL} flex flex-col gap-3 px-5`}>
      <div>
        <div className="flex items-center justify-between gap-3">
          <h3 id={id} className="text-xl font-semibold">
            {text.engines[run.engine]}
          </h3>
          {chip ? (
            <span className="rounded-control bg-accent-soft px-3 py-1.5 text-sm font-semibold text-accent">
              {chip}
            </span>
          ) : null}
        </div>
        <p className="text-sm text-ink-muted">
          {text.summary.engineLine(formatDay(run.date), run.answered_count)}
          {tag ? ` · ${tag}` : null}
        </p>
        <p className="mt-1">
          <QualityStatus run={run} />
        </p>
        {others.map((other) => (
          <p key={other.run_id} className="mt-1 flex flex-wrap items-center gap-2 text-sm">
            {text.assessment.latest(formatDay(other.date))}
            <QualityStatus run={other} />
          </p>
        ))}
      </div>
      <dl className="flex flex-col gap-3">
        {metrics.map((metric, at) => (
          <Metric key={metric} run={run} metric={metric} main={at === 0} />
        ))}
      </dl>
      {run.controls || run.label_agreement ? (
        <dl className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,13rem),1fr))] gap-4">
          {run.controls ? (
            <Fact
              label={text.summary.controls}
              value={`${run.controls.detected}/${run.controls.total}`}
              note={text.summary.controlsNote}
            />
          ) : null}
          {run.label_agreement ? (
            <Fact
              label={text.summary.agreement(run.label_agreement.labels_origin)}
              value={`${run.label_agreement.agreed}/${run.label_agreement.total}`}
              note={text.summary.includesAbstentions}
            />
          ) : null}
        </dl>
      ) : null}
      {run.engine === 'deepeval' ? (
        <div className="border-t border-line pt-3 text-sm text-ink-muted">
          <p>{text.summary.excluded}</p>
          {run.label_agreement?.labels_origin === 'ai_assisted' ? (
            <p>{text.summary.aiLabels}</p>
          ) : null}
        </div>
      ) : null}
    </section>
  )
}

export function QualitySummary({ runs }: { runs: readonly QualityRun[] }) {
  const reference = ENGINES.flatMap((engine) => referenceRun(runs, engine) ?? [])
  const number = (value: number | null) => (value === null ? text.unavailable : formatWhole(value))
  const columns = text.columns
  return (
    <>
      <div className="flex items-start gap-4 rounded-card border border-line bg-surface px-5 py-2.5 text-sm">
        <span className="text-accent">
          <Icon name="info" />
        </span>
        <p>
          <strong className="mr-2">{text.summary.experimentalTitle}</strong>
          <span className="text-ink-muted">{text.summary.experimental}</span>
        </p>
      </div>
      <SetStats runs={reference} total={runs.length} />
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-lg font-semibold">{text.summary.indicators}</h2>
        <p className="text-sm text-ink-muted">{text.summary.scale}</p>
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        {reference.map((run) => (
          <EnginePanel
            key={run.run_id}
            run={run}
            others={otherRuns(runs, run)}
            tag={runTag(run, runs)}
          />
        ))}
      </div>
      <div className={`${PANEL} flex items-center gap-4 px-5 py-3 text-sm`}>
        <span className="rounded-control bg-accent-soft p-3 text-accent">
          <Icon name="compare" />
        </span>
        <div>
          <h2 className="font-semibold">{text.summary.comparisonTitle}</h2>
          <p className="text-ink-muted">
            {hasComparableRuns(runs) ? text.summary.comparable : text.summary.noComparable}
          </p>
        </div>
      </div>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-lg font-semibold">{text.summary.consumption}</h2>
        <p className="text-sm text-ink-muted">{text.summary.consumptionNote}</p>
      </div>
      <QualityTable
        caption={text.summary.consumption}
        hideCaption
        headings={[
          columns.engine,
          columns.date,
          columns.requests,
          columns.inputTokens,
          columns.outputTokens,
          columns.retries,
          columns.latency,
        ]}
        numeric={[2, 3, 4, 5]}
        rows={runs.map((run) => ({
          key: run.run_id,
          cells: [
            text.engines[run.engine],
            runDay(run, runs),
            number(run.requests),
            number(run.judge_tokens.input),
            number(run.judge_tokens.output),
            number(run.retries),
            <span key="latency" className="text-ink-muted">
              {number(run.generation_latency_ms)}
            </span>,
          ],
        }))}
      />
      <p className="text-sm text-ink-muted">
        {text.summary.footer}
        {reference.every((run) => run.judge_model === run.generator_model)
          ? ` ${text.summary.sameModel}`
          : null}
      </p>
    </>
  )
}
