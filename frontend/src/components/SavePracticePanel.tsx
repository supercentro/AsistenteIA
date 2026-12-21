import { useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import { useDocumentAttemptCount, useSavePractice } from '../hooks/usePracticeHistory'
import { ApiError, messageFor } from '../lib/apiError'
import { attemptKey } from '../lib/attemptKey'
import { outcomeUnknown } from '../lib/outcome'
import { strings } from '../lib/strings.es'
import { ATTEMPT_LIMIT } from '../services/practiceHistoryService'
import type { StudentPracticeQuestion } from '../types/api'
import { Alert } from './Alert'
import { Button } from './Button'
import { STANDALONE_LINK } from '../lib/styles'

const text = strings.practiceHistory.save

interface Props {
  userId: string
  subjectId: string
  documentId: string
  questions: readonly StudentPracticeQuestion[]
  answers: ReadonlyMap<string, number>
  onSaving: (saving: boolean) => void
  onSaved: () => void
  onRestart: () => void
}

/** Nothing leaves the page until the student presses the button. */
export function SavePracticePanel({
  userId,
  subjectId,
  documentId,
  questions,
  answers,
  onSaving,
  onSaved,
  onRestart,
}: Props) {
  const save = useSavePractice(userId, subjectId, documentId)
  const count = useDocumentAttemptCount(userId, subjectId, documentId)
  // The same answers are sent again under the same key, so that a retry stores once.
  const sent = useRef<{ answers: ReadonlyMap<string, number>; key: string } | null>(null)
  const done = useRef<HTMLDivElement>(null)
  const saved = save.data

  useEffect(() => {
    if (saved) done.current?.focus()
  }, [saved])

  function onSave() {
    if (save.isPending) return
    if (sent.current?.answers !== answers) sent.current = { answers, key: attemptKey() }
    // The practice does not change while what was sent is on its way.
    onSaving(true)
    save.mutate(
      {
        attempt_key: sent.current.key,
        answers: questions.flatMap((question) => {
          const chosen = answers.get(question.id)
          return chosen === undefined
            ? []
            : [{ question_id: question.id, revision: question.revision, selected_option: chosen }]
        }),
      },
      { onSuccess: onSaved, onSettled: () => onSaving(false) },
    )
  }

  const history = (
    <Link
      className={`self-start ${STANDALONE_LINK}`}
      to={`/subjects/${subjectId}/practice-history`}
    >
      {text.history}
    </Link>
  )

  if (saved) {
    const { correct, answered, percent } = saved.attempt
    return (
      <div
        ref={done}
        tabIndex={-1}
        className="flex flex-col gap-2 rounded-card border border-line bg-surface p-4"
      >
        <div role="status" className="flex flex-col gap-1">
          <p className="font-medium">{text.done(correct, answered, percent)}</p>
          {saved.skipped > 0 ? <p>{text.skipped(saved.skipped)}</p> : null}
          {saved.removed_oldest ? <p>{text.removedOldest(ATTEMPT_LIMIT)}</p> : null}
        </div>
        {history}
        <Button variant="secondary" className="self-start" onClick={onRestart}>
          {strings.studentPractice.restart}
        </Button>
      </div>
    )
  }

  const error = save.error instanceof ApiError ? save.error : null
  // The student is told before anything is removed. If the count cannot be read, the standing
  // notice above already says that the oldest attempt goes; the server stays the authority.
  const atLimit = count.data !== undefined && count.data >= ATTEMPT_LIMIT
  return (
    <div className="flex flex-col gap-2 rounded-card border border-line bg-surface p-4">
      <p className="text-sm text-ink-muted">{text.notice(ATTEMPT_LIMIT)}</p>
      {atLimit ? <Alert variant="info">{text.atLimit(ATTEMPT_LIMIT)}</Alert> : null}
      {save.error && error?.status !== 401 ? (
        <Alert variant="error">
          {error?.status === 409
            ? text.changed
            : outcomeUnknown(save.error)
              ? text.unknownOutcome
              : error
                ? messageFor(error)
                : strings.errors.unknown}
        </Alert>
      ) : null}
      <Button
        className="self-start"
        pending={save.isPending}
        disabled={count.isPending}
        onClick={onSave}
      >
        {save.isPending ? text.working : atLimit ? text.actionAtLimit : text.action}
      </Button>
      {history}
    </div>
  )
}
