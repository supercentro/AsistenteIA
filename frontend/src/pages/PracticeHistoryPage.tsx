import { Breadcrumbs } from '../components/Breadcrumbs'
import { FocusHeading } from '../components/FocusHeading'
import { useState, type ReactNode } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Button } from '../components/Button'
import { ConfirmPanel } from '../components/ConfirmPanel'
import { EmptyState } from '../components/EmptyState'
import { LoadingState } from '../components/LoadingState'
import { PracticeProgressPanel } from '../components/PracticeProgressPanel'
import { PracticeRecommendationsPanel } from '../components/PracticeRecommendationsPanel'
import { PracticeUnread } from '../components/PracticeUnread'
import { RemovalFeedback } from '../components/RemovalFeedback'
import {
  useAttempt,
  useAttempts,
  useProgress,
  useRemovePractice,
} from '../hooks/usePracticeHistory'
import { useSession } from '../hooks/useSession'
import { adaptiveRecommendationsEnabled } from '../lib/features'
import { compareAttempts } from '../lib/practiceComparison'
import { strings } from '../lib/strings.es'
import { HISTORY_PAGE_SIZE } from '../services/practiceHistoryService'
import type { AttemptDetail, AttemptSummary } from '../types/api'
import { CARD_GRID, PANEL, STANDALONE_LINK } from '../lib/styles'

const text = strings.practiceHistory
const CARD = PANEL

export default function PracticeHistoryPage() {
  const { subjectId = '', attemptId } = useParams()
  const { user } = useSession()
  const userId = user?.id ?? ''
  if (attemptId === undefined) {
    return <History key={subjectId} userId={userId} subjectId={subjectId} />
  }
  return <Attempt key={attemptId} userId={userId} subjectId={subjectId} attemptId={attemptId} />
}

function Title({ title, crumbs }: { title: string; crumbs: ReactNode }) {
  return (
    <FocusHeading title={title} crumbs={crumbs}>
      <p className="max-w-[110ch] text-sm text-ink-muted">{text.notice}</p>
    </FocusHeading>
  )
}

/** The documents to practise, the level both history screens hang from. */
const documentsLevel = (subjectId: string) => ({
  to: `/subjects/${subjectId}/practice`,
  label: strings.studentPractice.documentsCrumb,
  name: strings.studentPractice.back,
})

interface Ids {
  userId: string
  subjectId: string
}

function History({ userId, subjectId }: Ids) {
  const [offset, setOffset] = useState(0)
  const [picked, setPicked] = useState<AttemptSummary[]>([])
  const attempts = useAttempts(userId, subjectId, offset)
  const progress = useProgress(userId, subjectId)
  const removal = useRemovePractice(userId)

  if (!attempts.data || !progress.data) {
    return (
      <PracticeUnread
        error={attempts.error ?? progress.error}
        missing={strings.studentPractice.unavailable.subject}
        retry={() => {
          void attempts.refetch()
          void progress.refetch()
        }}
      />
    )
  }
  const { items, total } = attempts.data

  function toggle(attempt: AttemptSummary) {
    setPicked((current) =>
      current.some((item) => item.id === attempt.id)
        ? current.filter((item) => item.id !== attempt.id)
        : [...current, attempt],
    )
  }
  // Two attempts of the same document: anything else cannot be compared.
  const cannotPick = (attempt: AttemptSummary) =>
    !picked.some((item) => item.id === attempt.id) &&
    (picked.length === 2 || picked.some((item) => item.document_id !== attempt.document_id))
  const forget = () => {
    setPicked([])
    setOffset(0)
  }
  const confirm = {
    confirmLabel: text.remove.confirm,
    workingLabel: text.remove.working,
    cancelLabel: text.remove.cancel,
    body: text.remove.body,
    busy: removal.isPending,
  }

  return (
    <div className="flex flex-col gap-4">
      <Title
        title={text.title}
        crumbs={
          <Breadcrumbs
            subjectId={subjectId}
            current={text.crumb}
            via={[documentsLevel(subjectId)]}
          />
        }
      />
      <RemovalFeedback error={removal.error} done={removal.isSuccess} />
      {adaptiveRecommendationsEnabled() ? (
        <PracticeRecommendationsPanel userId={userId} subjectId={subjectId} />
      ) : null}
      {total === 0 ? (
        <EmptyState message={text.empty} />
      ) : (
        <>
          <PracticeProgressPanel progress={progress.data} subjectId={subjectId} />
          <h2 className="text-lg font-semibold">{text.listTitle}</h2>
          <p className="text-sm text-ink-muted">{text.compare.hint}</p>
          <ul aria-label={text.listLabel} className={CARD_GRID}>
            {items.map((attempt) => (
              <li key={attempt.id} className={`flex flex-col gap-2 ${CARD}`}>
                <p className="break-words font-medium [overflow-wrap:anywhere]">
                  {text.attempt(attempt.filename, attempt.created_at)}
                </p>
                <p>{text.result(attempt.correct, attempt.answered, attempt.percent)}</p>
                <label className="flex min-h-11 items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={picked.some((item) => item.id === attempt.id)}
                    disabled={cannotPick(attempt)}
                    onChange={() => toggle(attempt)}
                  />
                  {text.compare.select(attempt.created_at)}
                </label>
                <Link
                  className={`self-start ${STANDALONE_LINK}`}
                  to={`/subjects/${subjectId}/practice-history/${attempt.id}`}
                >
                  {text.open(attempt.created_at)}
                </Link>
                <ConfirmPanel
                  {...confirm}
                  id={`attempt-${attempt.id}`}
                  triggerLabel={text.remove.one(attempt.created_at)}
                  triggerText={text.remove.oneShort}
                  question={text.remove.oneQuestion}
                  pending={
                    removal.isPending &&
                    removal.variables?.kind === 'attempt' &&
                    removal.variables.attemptId === attempt.id
                  }
                  onConfirm={() =>
                    removal.mutate(
                      { kind: 'attempt', subjectId, attemptId: attempt.id },
                      { onSettled: forget },
                    )
                  }
                />
              </li>
            ))}
          </ul>
          {total > HISTORY_PAGE_SIZE ? (
            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant="secondary"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - HISTORY_PAGE_SIZE))}
              >
                {text.newer}
              </Button>
              <Button
                variant="secondary"
                disabled={offset + HISTORY_PAGE_SIZE >= total}
                onClick={() => setOffset(offset + HISTORY_PAGE_SIZE)}
              >
                {text.older}
              </Button>
              <span className="text-sm">
                {text.range(offset + 1, offset + items.length, total)}
              </span>
            </div>
          ) : null}
          {picked.length === 2 ? (
            <Comparison
              userId={userId}
              subjectId={subjectId}
              ids={[picked[0]?.id, picked[1]?.id]}
            />
          ) : null}
          <ConfirmPanel
            {...confirm}
            id="subject-practice"
            triggerLabel={text.remove.subject}
            question={text.remove.subjectQuestion}
            pending={removal.isPending && removal.variables?.kind === 'subject'}
            onConfirm={() => removal.mutate({ kind: 'subject', subjectId }, { onSettled: forget })}
          />
        </>
      )}
    </div>
  )
}

function Comparison({
  userId,
  subjectId,
  ids,
}: Ids & { ids: [string | undefined, string | undefined] }) {
  const one = useAttempt(userId, subjectId, ids[0])
  const other = useAttempt(userId, subjectId, ids[1])
  if (one.error || other.error) {
    return (
      <PracticeUnread
        error={one.error ?? other.error}
        missing={text.detail.missing}
        retry={() => {
          void one.refetch()
          void other.refetch()
        }}
      />
    )
  }
  if (!one.data || !other.data) return <LoadingState label={text.loading} />
  const result = compareAttempts(one.data, other.data)
  const line = (attempt: AttemptDetail) => (
    <li>
      {text.compare.score(attempt.created_at, attempt.correct, attempt.answered, attempt.percent)}
    </li>
  )
  return (
    <section aria-labelledby="comparison-heading" className={`flex flex-col gap-2 ${CARD}`}>
      <h2 id="comparison-heading" className="text-lg font-semibold">
        {text.compare.title}
      </h2>
      <ul className="flex flex-col gap-1">
        {line(result.earlier)}
        {line(result.later)}
      </ul>
      <p role="status">
        {result.common === 0
          ? text.compare.nothingShared
          : text.compare.changes(result.common, result.improved, result.worsened)}
      </p>
    </section>
  )
}

function Attempt({ userId, subjectId, attemptId }: Ids & { attemptId: string }) {
  const query = useAttempt(userId, subjectId, attemptId)
  if (!query.data) {
    return (
      <PracticeUnread
        error={query.error}
        missing={text.detail.missing}
        retry={() => void query.refetch()}
      />
    )
  }
  const attempt = query.data
  return (
    <div className="flex flex-col gap-4">
      <Title
        title={text.attempt(attempt.filename, attempt.created_at)}
        crumbs={
          <Breadcrumbs
            subjectId={subjectId}
            current={attempt.filename}
            via={[
              documentsLevel(subjectId),
              {
                to: `/subjects/${subjectId}/practice-history`,
                label: text.crumb,
                name: text.detail.back,
              },
            ]}
          />
        }
      />
      <p className="font-medium">
        {text.result(attempt.correct, attempt.answered, attempt.percent)}
      </p>
      <ol className="flex flex-col gap-3">
        {attempt.answers.map((answer, index) => (
          <li key={answer.question_id} className={`flex flex-col gap-2 ${CARD}`}>
            <h2 className="font-semibold">{text.detail.question(index + 1)}</h2>
            <p className="font-medium">
              {answer.is_correct ? text.detail.right : text.detail.wrong}
            </p>
            <p className="break-words text-sm [overflow-wrap:anywhere]">
              {answer.topic?.title ?? text.cumulative.noTopic}
            </p>
            {answer.question ? (
              <>
                <p className="break-words [overflow-wrap:anywhere]">{answer.question.text}</p>
                <p className="break-words [overflow-wrap:anywhere]">
                  {text.detail.chosen(answer.question.options[answer.selected_option] ?? '')}
                </p>
                {answer.is_correct ? null : (
                  <p className="break-words [overflow-wrap:anywhere]">
                    {text.detail.correct(
                      answer.question.options[answer.question.correct_option] ?? '',
                    )}
                  </p>
                )}
                <p className="whitespace-pre-line break-words [overflow-wrap:anywhere]">
                  {answer.question.explanation}
                </p>
              </>
            ) : (
              <p className="text-sm text-ink-muted">{text.detail.changed}</p>
            )}
          </li>
        ))}
      </ol>
    </div>
  )
}
