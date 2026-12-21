import { useId } from 'react'
import { Link } from 'react-router-dom'
import { usePracticeRecommendations } from '../hooks/usePracticeRecommendations'
import { strings } from '../lib/strings.es'
import type { RecommendationItem } from '../types/api'
import { LoadingState } from './LoadingState'
import { STANDALONE_LINK } from '../lib/styles'

const text = strings.practiceRecommendations

function sentence(item: RecommendationItem): string {
  const topic = item.title ?? strings.practiceHistory.cumulative.noTopic
  const wrong = item.answered - (item.correct ?? 0)
  switch (item.kind) {
    case 'reinforce':
      return text.reinforce(topic, item.filename, wrong, item.answered)
    case 'look':
      return text.look(topic, item.filename, wrong, item.answered)
    case 'continue':
      return text.continue(item.filename, item.answered, item.published ?? 0)
    case 'start':
      return text.start(item.filename, item.published ?? 0)
  }
}

/**
 * What to practise next, by fixed rules over the student's own saved practice. It speaks of the
 * practice and never of the student, shows the rule and the figures of each item, and keeps its
 * own loading and error states so the rest of the page does not depend on it.
 */
export function PracticeRecommendationsPanel({
  userId,
  subjectId,
}: {
  userId: string
  subjectId: string
}) {
  const heading = useId()
  const query = usePracticeRecommendations(userId, subjectId)
  return (
    <section
      aria-labelledby={heading}
      className="flex flex-col gap-3 rounded-card border border-line bg-surface p-4"
    >
      <h2 id={heading} className="text-lg font-semibold">
        {text.title}
      </h2>
      <p className="text-sm text-ink-muted">{text.notice}</p>
      <Body query={query} subjectId={subjectId} />
    </section>
  )
}

function Body({
  query,
  subjectId,
}: {
  query: ReturnType<typeof usePracticeRecommendations>
  subjectId: string
}) {
  if (query.isPending) return <LoadingState label={text.loading} />
  if (query.isError) {
    return (
      <div role="alert" className="flex flex-col items-start gap-2">
        <p>{text.error}</p>
        <button type="button" className={STANDALONE_LINK} onClick={() => void query.refetch()}>
          {text.retry}
        </button>
      </div>
    )
  }
  const { attempts, total, items } = query.data
  if (attempts === 0) return <p role="status">{text.needsPractice}</p>
  if (items.length === 0) return <p role="status">{text.nothing}</p>
  return (
    <>
      <ul aria-label={text.listLabel} className="flex flex-col gap-3">
        {items.map((item) => (
          <li
            key={`${item.kind}-${item.document_id}-${item.title ?? ''}`}
            className="flex flex-col gap-1"
          >
            <p className="break-words [overflow-wrap:anywhere]">{sentence(item)}</p>
            <p className="text-sm text-ink-muted">{text.rule[item.kind]}</p>
            {item.few ? <p className="text-sm text-ink-muted">{text.few}</p> : null}
            <Link
              className={`self-start ${STANDALONE_LINK}`}
              to={`/subjects/${subjectId}/practice/${item.document_id}`}
            >
              {text.practise(item.filename)}
            </Link>
          </li>
        ))}
      </ul>
      {total > items.length ? <p className="text-sm">{text.shown(items.length, total)}</p> : null}
    </>
  )
}
