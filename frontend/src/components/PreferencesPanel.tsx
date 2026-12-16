import { useEffect, useId, useRef, useState } from 'react'
import { usePreferences } from '../hooks/usePreferences'
import { useRemovePreferences } from '../hooks/useRemovePreferences'
import { useSavePreferences } from '../hooks/useSavePreferences'
import { useSession } from '../hooks/useSession'
import { ApiError } from '../lib/apiError'
import { studentPreferencesEnabled } from '../lib/features'
import { outcomeUnknown } from '../lib/outcome'
import { strings } from '../lib/strings.es'
import type { PreferencesResponse } from '../types/api'
import { Alert } from './Alert'
import { Button } from './Button'

const text = strings.preferences

type Length = NonNullable<PreferencesResponse['answer_length']>
type Style = NonNullable<PreferencesResponse['explanation_style']>
interface Choices {
  length: Length | null
  style: Style | null
}
const NONE: Choices = { length: null, style: null }
const LENGTHS: readonly Length[] = ['brief', 'detailed']
const STYLES: readonly Style[] = ['step_by_step', 'with_examples']

/**
 * Explanation preferences of a student for one subject (change `student-learning-profile`). It
 * exists only for a student and only where the build switch is on; the backend setting decides
 * whether the routes answer. Nothing is written to the browser: the values live in the query cache.
 */
export function PreferencesPanel({ subjectId }: { subjectId: string }) {
  const { user } = useSession()
  if (!studentPreferencesEnabled() || user?.role !== 'student') {
    return null
  }
  return <PanelBody userId={user.id} subjectId={subjectId} />
}

type Outcome =
  | { kind: 'saved'; labels: string[] }
  | { kind: 'removed' }
  | { kind: 'failed'; message: string; unknown: boolean }
  | { kind: 'notEnrolled' }
  | null

function PanelBody({ userId, subjectId }: { userId: string; subjectId: string }) {
  const headingId = useId()
  const noticeId = useId()
  const stored = usePreferences(userId, subjectId, true)
  const save = useSavePreferences(userId, subjectId)
  const remove = useRemovePreferences(userId, subjectId)
  const [draft, setDraft] = useState<Choices | null>(null)
  const [outcome, setOutcome] = useState<Outcome>(null)
  const heading = useRef<HTMLHeadingElement>(null)
  // Synchronous guard: a second activation before the next render must not send a second request.
  const inFlight = useRef(false)

  // A message must not stay inside a collapsed panel: open it when there is something to report.
  const details = useRef<HTMLDetailsElement>(null)
  const readFailed = stored.isError && stored.data === undefined
  useEffect(() => {
    if ((outcome !== null || readFailed) && details.current) {
      details.current.open = true
    }
  }, [outcome, readFailed])

  const readError = stored.error instanceof ApiError ? stored.error : null
  if (readError?.status === 401) {
    return null
  }
  const busy = save.isPending || remove.isPending
  const notEnrolled = outcome?.kind === 'notEnrolled'
  const current: Choices = notEnrolled
    ? NONE
    : (draft ?? {
        length: stored.data?.answer_length ?? null,
        style: stored.data?.explanation_style ?? null,
      })
  const hasStored =
    !notEnrolled && (stored.data?.answer_length != null || stored.data?.explanation_style != null)

  function fail(error: Error, message: string) {
    setDraft(null)
    if (error instanceof ApiError && error.status === 401) {
      return
    }
    if (error instanceof ApiError && error.status === 404) {
      setOutcome({ kind: 'notEnrolled' })
      return
    }
    if (error instanceof ApiError && error.status === 403 && error.code === 'CONSENT_REQUIRED') {
      return
    }
    const unknown = outcomeUnknown(error)
    setOutcome({ kind: 'failed', message: unknown ? text.unknownOutcome : message, unknown })
  }

  function onSave() {
    if (busy || inFlight.current) {
      return
    }
    inFlight.current = true
    setOutcome(null)
    save.mutate(
      { answer_length: current.length, explanation_style: current.style },
      {
        onSuccess: (response) => {
          setDraft(null)
          const labels = [response.answer_length, response.explanation_style]
            .filter((value): value is Length | Style => value !== null)
            .map((value) => text.options[value])
          setOutcome({ kind: 'saved', labels })
        },
        onError: (error) => fail(error, text.saveFailed),
        onSettled: () => {
          inFlight.current = false
        },
      },
    )
  }

  function onRemove() {
    if (busy || inFlight.current) {
      return
    }
    inFlight.current = true
    setOutcome(null)
    remove.mutate(undefined, {
      onSuccess: () => {
        setDraft(null)
        setOutcome({ kind: 'removed' })
        // The focused button disappears with the stored values: keep the focus inside the panel.
        heading.current?.focus()
      },
      onError: (error) => fail(error, text.removeFailed),
      onSettled: () => {
        inFlight.current = false
      },
    })
  }

  function onReadAgain() {
    setOutcome(null)
    setDraft(null)
    void stored.refetch()
  }

  let body
  if (readError?.status === 404) {
    body = <p>{text.unavailable}</p>
  } else if (stored.isPending) {
    body = <p role="status">{text.loading}</p>
  } else if (stored.data === undefined) {
    body = (
      <div className="flex flex-col gap-2">
        <Alert variant="error">{text.loadFailed}</Alert>
        <div>
          <Button variant="secondary" onClick={() => void stored.refetch()}>
            {text.retry}
          </Button>
        </div>
      </div>
    )
  } else {
    body = (
      <div className="flex flex-col gap-4">
        <p className="text-sm text-ink-muted">{text.intro}</p>
        <Group
          legend={text.lengthLegend}
          name={`length-${subjectId}`}
          options={LENGTHS}
          value={current.length}
          disabled={busy || notEnrolled}
          onChange={(length) => setDraft({ ...current, length })}
        />
        <Group
          legend={text.styleLegend}
          name={`style-${subjectId}`}
          options={STYLES}
          value={current.style}
          disabled={busy || notEnrolled}
          onChange={(style) => setDraft({ ...current, style })}
        />
        {stored.isError ? <Alert variant="info">{text.staleRead}</Alert> : null}
        {outcome?.kind === 'saved' ? (
          <Alert variant="success">{text.saved(outcome.labels)}</Alert>
        ) : null}
        {outcome?.kind === 'removed' ? <Alert variant="success">{text.removed}</Alert> : null}
        {outcome?.kind === 'notEnrolled' ? <Alert variant="error">{text.notEnrolled}</Alert> : null}
        {outcome?.kind === 'failed' ? (
          <div className="flex flex-col gap-2">
            <Alert variant="error">{outcome.message}</Alert>
            {outcome.unknown ? (
              <div>
                <Button variant="secondary" onClick={onReadAgain}>
                  {text.readAgain}
                </Button>
              </div>
            ) : null}
          </div>
        ) : null}
        {notEnrolled ? null : (
          <div className="flex flex-col gap-2">
            <p id={noticeId} className="text-sm text-ink-muted">
              {text.notice}
            </p>
            <div className="flex flex-wrap gap-2">
              <Button
                variant="secondary"
                pending={save.isPending}
                disabled={busy}
                aria-describedby={noticeId}
                onClick={onSave}
              >
                {save.isPending ? text.saving : text.save}
              </Button>
              {hasStored ? (
                <Button
                  variant="secondary"
                  pending={remove.isPending}
                  disabled={busy}
                  onClick={onRemove}
                >
                  {remove.isPending ? text.removing : text.remove}
                </Button>
              ) : null}
            </div>
          </div>
        )}
      </div>
    )
  }

  return (
    <section
      aria-labelledby={headingId}
      className="rounded-card border border-line bg-surface px-4"
    >
      <details ref={details}>
        <summary className="min-h-11 cursor-pointer rounded-control py-3 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent">
          <h2
            id={headingId}
            ref={heading}
            tabIndex={-1}
            className="inline text-sm font-semibold focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent"
          >
            {text.heading}
          </h2>
        </summary>
        <div className="flex flex-col gap-3 pb-4">{body}</div>
      </details>
    </section>
  )
}

interface GroupProps<T extends Length | Style> {
  legend: string
  name: string
  options: readonly T[]
  value: T | null
  disabled: boolean
  onChange: (value: T | null) => void
}

/** One question: "no preference" first, then the closed options; native radios, native keyboard. */
function Group<T extends Length | Style>({
  legend,
  name,
  options,
  value,
  disabled,
  onChange,
}: GroupProps<T>) {
  return (
    <fieldset className="flex min-w-0 flex-col gap-1" disabled={disabled}>
      <legend className="text-sm font-medium">{legend}</legend>
      {[null, ...options].map((option) => (
        <label
          key={option ?? 'none'}
          className="flex min-h-11 items-center gap-2 break-words text-sm"
        >
          <input
            type="radio"
            name={name}
            className="h-4 w-4 accent-accent focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
            checked={value === option}
            onChange={() => onChange(option)}
          />
          {option === null ? text.none : text.options[option]}
        </label>
      ))}
    </fieldset>
  )
}
