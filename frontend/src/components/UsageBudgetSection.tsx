import { strings } from '../lib/strings.es'
import { PANEL } from '../lib/styles'
import { formatUsd, orUnknown } from '../lib/usageFormat'
import type { UsageBudget } from '../types/api'

const text = strings.usage.budget
type State = UsageBudget['daily_status']

// The state is said in words; the mark and the border only help to find it.
const MARKS: Record<State, string> = {
  within: '✓',
  passed: '!',
  not_configured: '–',
  cannot_be_checked: '?',
}
const BORDERS: Record<State, string> = {
  within: 'border-line',
  passed: 'border-danger border-2',
  not_configured: 'border-line',
  cannot_be_checked: 'border-warning-line border-2',
}

function Status({ state }: { state: State }) {
  return (
    <p className="font-semibold">
      <span aria-hidden="true">{MARKS[state]} </span>
      <span>{text.states[state]}</span>
    </p>
  )
}

export function UsageBudgetSection({ budget }: { budget: UsageBudget }) {
  return (
    <section aria-labelledby="usage-budget" className={`${PANEL} flex flex-col gap-2`}>
      <h2 id="usage-budget" className="text-base font-semibold">
        {text.heading}
      </h2>
      <p className="text-sm text-ink-muted">{text.note}</p>
      <div className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,15rem),1fr))] gap-3">
        <div className={`rounded-control border bg-canvas p-3 ${BORDERS[budget.daily_status]}`}>
          <Status state={budget.daily_status} />
          <p className="text-sm">{text.requests(budget.requests_today)}</p>
          {budget.daily_requests_limit === null ? null : (
            <p className="text-sm">{text.requestsLimit(budget.daily_requests_limit)}</p>
          )}
          {budget.requests_today_uncounted > 0 ? (
            <p className="text-sm">
              {strings.usage.withoutAttempts(budget.requests_today_uncounted)}
            </p>
          ) : null}
        </div>
        <div className={`rounded-control border bg-canvas p-3 ${BORDERS[budget.monthly_status]}`}>
          <Status state={budget.monthly_status} />
          <p className="text-sm">{text.monthCost(orUnknown(budget.month_cost_usd, formatUsd))}</p>
          {budget.monthly_cost_limit_usd === null ? null : (
            <p className="text-sm">{text.costLimit(formatUsd(budget.monthly_cost_limit_usd))}</p>
          )}
          {budget.month_calls_without_cost > 0 ? (
            <p className="text-sm">{strings.usage.withoutCost(budget.month_calls_without_cost)}</p>
          ) : null}
        </div>
      </div>
    </section>
  )
}
