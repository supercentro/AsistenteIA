import { type FormEvent, useState } from 'react'
import { Button } from '../components/Button'
import { EmptyState } from '../components/EmptyState'
import { ErrorState } from '../components/ErrorState'
import { FormField } from '../components/FormField'
import { LoadingState } from '../components/LoadingState'
import { UsageBudgetSection } from '../components/UsageBudgetSection'
import { UsageFiguresView } from '../components/UsageFiguresView'
import { useFocusOnMount } from '../hooks/useFocusOnMount'
import { useLlmUsage } from '../hooks/useLlmUsage'
import { useSession } from '../hooks/useSession'
import { formatDay } from '../lib/activityFormat'
import { ApiError, messageFor } from '../lib/apiError'
import { strings } from '../lib/strings.es'
import type { UsageFilters } from '../services/llmUsageService'
import ForbiddenPage from './ForbiddenPage'

const text = strings.usage
const NO_FILTERS: UsageFilters = { from: '', to: '', model: '' }

/** Aggregated model usage for an administrator (change `llm-usage-dashboard`). */
export default function AdminUsagePage() {
  const { user } = useSession()
  const heading = useFocusOnMount<HTMLHeadingElement>()
  const [draft, setDraft] = useState(NO_FILTERS)
  const [applied, setApplied] = useState(NO_FILTERS)
  const [reversed, setReversed] = useState(false)
  const query = useLlmUsage(user?.id ?? '', applied)
  const error = query.error instanceof ApiError ? query.error : null

  if (error?.status === 403) return <ForbiddenPage />

  function submit(event: FormEvent) {
    event.preventDefault()
    const wrong = draft.from !== '' && draft.to !== '' && draft.from > draft.to
    setReversed(wrong)
    if (!wrong) setApplied(draft)
  }

  function reset() {
    setReversed(false)
    setDraft(NO_FILTERS)
    setApplied(NO_FILTERS)
  }

  const models = query.data?.models ?? []
  // A chosen model stays selectable while the answer that lists it is not there.
  const options = draft.model && !models.includes(draft.model) ? [...models, draft.model] : models

  function results() {
    if (error?.status === 404) return <EmptyState message={text.notEnabled} />
    if (error?.status === 422) {
      return (
        <p
          role="alert"
          className="rounded-control border border-danger-line bg-danger-soft p-4 text-danger-ink"
        >
          {text.invalidFilter}
        </p>
      )
    }
    if (query.isPending || error?.status === 401) return <LoadingState label={text.loading} />
    if (error || query.data === undefined) {
      return (
        <ErrorState
          message={error ? messageFor(error) : strings.errors.unknown}
          onRetry={() => void query.refetch()}
        />
      )
    }
    const data = query.data
    return (
      <div aria-busy={query.isPlaceholderData} className="flex flex-col gap-6">
        <p className="text-sm text-ink-muted">
          {text.period(formatDay(data.first_day), formatDay(data.last_day))}
        </p>
        {data.recording ? null : (
          <p role="status" className="rounded-control border border-warning-line bg-surface p-4">
            {text.notRecording}
          </p>
        )}
        <UsageBudgetSection budget={data.budget} />
        {data.rows.length === 0 ? (
          <EmptyState message={text.noData} />
        ) : (
          <UsageFiguresView data={data} />
        )}
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-6">
      <h1 ref={heading} tabIndex={-1} className="text-2xl font-semibold">
        {text.title}
      </h1>
      <p className="text-sm text-ink-muted">{text.estimate}</p>
      <form onSubmit={submit} noValidate className="flex flex-wrap items-end gap-3">
        <FormField
          name="from"
          type="date"
          label={text.from}
          value={draft.from}
          error={reversed ? text.reversed : undefined}
          onChange={(event) => setDraft({ ...draft, from: event.target.value })}
        />
        <FormField
          name="to"
          type="date"
          label={text.to}
          value={draft.to}
          onChange={(event) => setDraft({ ...draft, to: event.target.value })}
        />
        <label className="flex flex-col gap-1 text-sm font-medium text-ink">
          {text.model}
          <select
            name="model"
            value={draft.model}
            onChange={(event) => setDraft({ ...draft, model: event.target.value })}
            className="min-h-11 rounded-control border border-control-line bg-surface px-3 py-2 font-normal focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent"
          >
            <option value="">{text.allModels}</option>
            {options.map((model) => (
              <option key={model} value={model}>
                {model}
              </option>
            ))}
          </select>
        </label>
        <Button type="submit">{text.apply}</Button>
        <Button type="button" variant="secondary" onClick={reset}>
          {text.reset}
        </Button>
      </form>
      {results()}
    </div>
  )
}
