import { useId } from 'react'
import { Link } from 'react-router-dom'
import { learningProgressEnabled } from '../lib/features'
import { strings } from '../lib/strings.es'
import type { ProgressResponse } from '../types/api'
import { STANDALONE_LINK } from '../lib/styles'

const text = strings.practiceHistory.cumulative

/** Figures over every stored attempt, kept apart from the result of each one. */
export function PracticeProgressPanel({
  progress,
  subjectId,
}: {
  progress: ProgressResponse
  subjectId: string
}) {
  const heading = useId()
  const { correct, answered, percent } = progress.subject
  if (percent === null) return null
  // One entry per document that has figures; only with the progress views switched on.
  const documents = learningProgressEnabled()
    ? [...new Map(progress.topics.map((topic) => [topic.document_id, topic.filename])).entries()]
    : []
  return (
    <section
      aria-labelledby={heading}
      className="flex flex-col gap-3 rounded-card border border-line bg-surface p-4"
    >
      <h2 id={heading} className="text-lg font-semibold">
        {text.title}
      </h2>
      <p className="text-sm text-ink-muted">{text.explanation}</p>
      <p className="font-medium">{text.subject(correct, answered, percent)}</p>
      <ul className="flex flex-col gap-2">
        {progress.topics.map((topic) => (
          <li key={`${topic.document_id}-${topic.title ?? ''}`}>
            <p className="break-words [overflow-wrap:anywhere]">
              {text.topic(
                topic.title ?? text.noTopic,
                topic.filename,
                topic.correct,
                topic.answered,
                topic.percent,
              )}
            </p>
            {topic.suggestion === 'none' ? null : (
              <p className="text-sm font-medium">
                {topic.suggestion === 'reinforce' ? text.reinforce : text.look}
              </p>
            )}
          </li>
        ))}
      </ul>
      {progress.topics.some((topic) => topic.few) ? (
        <p className="text-sm text-ink-muted">{text.fewAnswers}</p>
      ) : null}
      {documents.map(([documentId, filename]) => (
        <Link
          key={documentId}
          className={`self-start ${STANDALONE_LINK}`}
          to={`/subjects/${subjectId}/practice-evolution/${documentId}`}
        >
          {strings.learningProgress.evolutionLink(filename)}
        </Link>
      ))}
    </section>
  )
}
