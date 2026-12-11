import { formatDay } from '../lib/activityFormat'
import { strings } from '../lib/strings.es'
import { formatCount, formatMs, formatUsd, orUnknown } from '../lib/usageFormat'
import type { LlmUsageResponse } from '../types/api'
import { BarTable } from './BarTable'
import { MetricCard } from './MetricCard'

const text = strings.usage

function Indicators({ data }: { data: LlmUsageResponse }) {
  const totals = data.totals
  const cards: [string, string][] = [
    [text.calls, formatCount(totals.calls)],
    [text.failures, formatCount(totals.failures)],
    [text.retries, orUnknown(totals.retries, formatCount)],
    [text.inputTokens, orUnknown(totals.input_tokens, formatCount)],
    [text.outputTokens, orUnknown(totals.output_tokens, formatCount)],
    [text.cost, orUnknown(totals.estimated_cost_usd, formatUsd)],
    [text.latencyAvg, orUnknown(totals.latency_avg_ms, formatMs)],
    [text.latencyMax, orUnknown(totals.latency_max_ms, formatMs)],
  ]
  const notes = [
    totals.calls_without_attempts > 0 ? text.withoutAttempts(totals.calls_without_attempts) : null,
    totals.calls_without_tokens > 0 ? text.withoutTokens(totals.calls_without_tokens) : null,
    totals.calls_without_cost > 0 ? text.withoutCost(totals.calls_without_cost) : null,
    data.fake_model_calls > 0 ? text.fakeCalls(data.fake_model_calls) : null,
  ].filter((note) => note !== null)
  return (
    <section aria-labelledby="usage-indicators" className="flex flex-col gap-3">
      <h2 id="usage-indicators" className="text-lg font-semibold">
        {text.indicators}
      </h2>
      <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map(([label, value]) => (
          <MetricCard key={label} label={label}>
            {value}
          </MetricCard>
        ))}
      </dl>
      {notes.map((note) => (
        <p key={note} className="text-sm text-slate-600">
          {note}
        </p>
      ))}
    </section>
  )
}

/** The figures of the chosen period: indicators, one table with bars per measure and the detail. */
export function UsageFiguresView({ data }: { data: LlmUsageResponse }) {
  const { days, totals } = data
  const byDay = (values: (day: (typeof days)[number]) => (number | null)[]) =>
    days.map((day) => ({ key: day.day, label: formatDay(day.day), values: values(day) }))
  const outcomes = Object.entries(text.outcomes) as [keyof typeof text.outcomes, string][]
  return (
    <>
      <Indicators data={data} />
      {days.length > 0 ? (
        <>
          <BarTable
            caption={text.byDayCalls}
            rowHeading={text.day}
            columns={[{ label: text.calls }, { label: text.failures }]}
            rows={byDay((day) => [day.calls, day.failures])}
          />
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
          <BarTable
            caption={text.byDayCost}
            rowHeading={text.day}
            columns={[
              { label: text.cost, format: formatUsd },
              { label: text.callsWithoutCost, bar: false },
            ]}
            rows={byDay((day) => [day.estimated_cost_usd, day.calls_without_cost])}
          />
          <BarTable
            caption={text.byDayLatency}
            rowHeading={text.day}
            columns={[
              { label: text.latencyAvg, format: formatMs },
              { label: text.latencyMax, format: formatMs },
            ]}
            rows={byDay((day) => [day.latency_avg_ms, day.latency_max_ms])}
          />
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
        </>
      ) : null}
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-sm">
          <caption className="mb-2 text-left text-lg font-semibold">{text.detail}</caption>
          <thead>
            <tr className="border-b border-slate-300 text-slate-600">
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
                <th key={heading} scope="col" className="py-1 pr-3 font-normal">
                  {heading}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="tabular-nums">
            {data.rows.map((row) => (
              <tr
                key={`${row.day} ${row.backend} ${row.model}`}
                className="border-b border-slate-200"
              >
                <td className="py-2 pr-3 whitespace-nowrap">{formatDay(row.day)}</td>
                <td className="py-2 pr-3 [overflow-wrap:anywhere]">
                  <bdi>{row.model}</bdi>
                </td>
                <td className="py-2 pr-3">{text.backends[row.backend]}</td>
                <td className="py-2 pr-3">{formatCount(row.calls)}</td>
                <td className="py-2 pr-3">{formatCount(row.failures)}</td>
                <td className="py-2 pr-3">{orUnknown(row.retries, formatCount)}</td>
                <td className="py-2 pr-3">{orUnknown(row.input_tokens, formatCount)}</td>
                <td className="py-2 pr-3">{orUnknown(row.output_tokens, formatCount)}</td>
                <td className="py-2 pr-3">{orUnknown(row.estimated_cost_usd, formatUsd)}</td>
                <td className="py-2 pr-3">{orUnknown(row.latency_avg_ms, formatMs)}</td>
                <td className="py-2 pr-3">{orUnknown(row.latency_max_ms, formatMs)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
