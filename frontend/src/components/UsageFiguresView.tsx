import type { ReactNode } from 'react'
import { formatDay } from '../lib/activityFormat'
import { strings } from '../lib/strings.es'
import { AUTO_GRID, PANEL } from '../lib/styles'
import { formatCount, formatMs, formatUsd, orUnknown } from '../lib/usageFormat'
import type { LlmUsageResponse } from '../types/api'
import { BarTable } from './BarTable'
import { ColumnChart } from './ColumnChart'
import type { IconName } from './icons'
import { MetricCard } from './MetricCard'

const text = strings.usage

function Indicators({ data }: { data: LlmUsageResponse }) {
  const totals = data.totals
  const cards: [string, string, IconName][] = [
    [text.calls, formatCount(totals.calls), 'calls'],
    [text.failures, formatCount(totals.failures), 'signals'],
    [text.retries, orUnknown(totals.retries, formatCount), 'retry'],
    [text.inputTokens, orUnknown(totals.input_tokens, formatCount), 'layers'],
    [text.outputTokens, orUnknown(totals.output_tokens, formatCount), 'layers'],
    [text.cost, orUnknown(totals.estimated_cost_usd, formatUsd), 'cost'],
    [text.latencyAvg, orUnknown(totals.latency_avg_ms, formatMs), 'clock'],
    [text.latencyMax, orUnknown(totals.latency_max_ms, formatMs), 'clock'],
  ]
  const notes = [
    totals.calls_without_attempts > 0 ? text.withoutAttempts(totals.calls_without_attempts) : null,
    totals.calls_without_tokens > 0 ? text.withoutTokens(totals.calls_without_tokens) : null,
    totals.calls_without_cost > 0 ? text.withoutCost(totals.calls_without_cost) : null,
    data.fake_model_calls > 0 ? text.fakeCalls(data.fake_model_calls) : null,
  ].filter((note) => note !== null)
  return (
    <section aria-labelledby="usage-indicators" className="flex flex-col gap-3">
      <h2 id="usage-indicators" className="sr-only">
        {text.indicators}
      </h2>
      <dl className={AUTO_GRID}>
        {cards.map(([label, value, icon]) => (
          <MetricCard key={label} label={label} icon={icon}>
            {value}
          </MetricCard>
        ))}
      </dl>
      {notes.length > 0 ? (
        <div className="flex flex-wrap gap-x-6 gap-y-1 text-sm text-ink-muted">
          {notes.map((note) => (
            <p key={note}>{note}</p>
          ))}
        </div>
      ) : null}
    </section>
  )
}

/** The figures of the chosen period: indicators, one table with bars per measure and the detail. */
export function UsageFiguresView({
  data,
  aside,
}: {
  data: LlmUsageResponse
  /** Shown beside the chart where there is room (the budget). */
  aside: ReactNode
}) {
  const { days, totals } = data
  const byDay = (values: (day: (typeof days)[number]) => (number | null)[]) =>
    days.map((day) => ({ key: day.day, label: formatDay(day.day), values: values(day) }))
  const outcomes = Object.entries(text.outcomes) as [keyof typeof text.outcomes, string][]
  return (
    <>
      <Indicators data={data} />
      <div
        className={`grid grid-cols-1 items-start gap-4 ${days.length > 0 ? 'xl:grid-cols-[minmax(0,1fr)_22rem]' : ''}`}
      >
        {days.length > 0 ? (
          <div className={PANEL}>
            <div className="hidden md:block">
              <ColumnChart
                title={text.byDayCalls}
                series={[
                  { label: text.calls, tone: 'accent' },
                  { label: text.failures, tone: 'alt' },
                ]}
                rows={byDay((day) => [day.calls, day.failures])}
                unknown={text.unknown}
              />
            </div>
            <div className="md:sr-only md:[&_.overflow-x-auto]:overflow-visible">
              <BarTable
                caption={text.byDayCalls}
                rowHeading={text.day}
                columns={[{ label: text.calls }, { label: text.failures }]}
                rows={byDay((day) => [day.calls, day.failures])}
              />
            </div>
          </div>
        ) : null}
        {aside}
      </div>
      {days.length > 0 ? (
        <div className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,28rem),1fr))] items-start gap-4">
          <div className={PANEL}>
            <BarTable
              caption={text.byDayTokens}
              rowHeading={text.day}
              columns={[
                { label: text.inputTokens },
                { label: text.outputTokens },
                { label: text.callsWithoutTokens, bar: false },
              ]}
              rows={byDay((day) => [day.input_tokens, day.output_tokens, day.calls_without_tokens])}
            />
          </div>
          <div className={PANEL}>
            <BarTable
              caption={text.byDayCost}
              rowHeading={text.day}
              columns={[
                { label: text.cost, format: formatUsd },
                { label: text.callsWithoutCost, bar: false },
              ]}
              rows={byDay((day) => [day.estimated_cost_usd, day.calls_without_cost])}
            />
          </div>
          <div className={PANEL}>
            <BarTable
              caption={text.byDayLatency}
              rowHeading={text.day}
              columns={[
                { label: text.latencyAvg, format: formatMs },
                { label: text.latencyMax, format: formatMs },
              ]}
              rows={byDay((day) => [day.latency_avg_ms, day.latency_max_ms])}
            />
          </div>
          <div className={PANEL}>
            <BarTable
              caption={text.byOutcome}
              rowHeading={text.outcome}
              columns={[{ label: text.calls }]}
              rows={outcomes.map(([key, label]) => ({
                key,
                label,
                values: [totals.errors[key]],
              }))}
            />
          </div>
        </div>
      ) : null}
      <div className={`${PANEL} overflow-x-auto`}>
        <table className="w-full border-collapse text-left text-sm">
          <caption className="mb-2 text-left text-base font-semibold">{text.detail}</caption>
          <thead>
            <tr className="border-b border-line bg-head text-ink-muted">
              {[
                text.day,
                text.model,
                text.backend,
                text.calls,
                text.failures,
                text.retries,
                text.inputTokens,
                text.outputTokens,
                text.cost,
                text.latencyAvg,
                text.latencyMax,
              ].map((heading) => (
                <th key={heading} scope="col" className="px-2 py-2 font-medium">
                  {heading}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="tabular-nums">
            {data.rows.map((row) => (
              <tr key={`${row.day} ${row.backend} ${row.model}`} className="border-b border-line">
                <td className="px-2 py-2 whitespace-nowrap">{formatDay(row.day)}</td>
                <td className="px-2 py-2 [overflow-wrap:anywhere]">
                  <bdi>{row.model}</bdi>
                </td>
                <td className="px-2 py-2">{text.backends[row.backend]}</td>
                <td className="px-2 py-2">{formatCount(row.calls)}</td>
                <td className="px-2 py-2">{formatCount(row.failures)}</td>
                <td className="px-2 py-2">{orUnknown(row.retries, formatCount)}</td>
                <td className="px-2 py-2">{orUnknown(row.input_tokens, formatCount)}</td>
                <td className="px-2 py-2">{orUnknown(row.output_tokens, formatCount)}</td>
                <td className="px-2 py-2">{orUnknown(row.estimated_cost_usd, formatUsd)}</td>
                <td className="px-2 py-2">{orUnknown(row.latency_avg_ms, formatMs)}</td>
                <td className="px-2 py-2">{orUnknown(row.latency_max_ms, formatMs)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
