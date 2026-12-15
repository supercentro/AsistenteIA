import { useId } from 'react'
import { strings } from '../lib/strings.es'
import type { ProgressResponse } from '../types/api'

const text = strings.practiceHistory.cumulative

/** Figures over every stored attempt, kept apart from the result of each one. */
export function PracticeProgressPanel({ progress }: { progress: ProgressResponse }) {
  const heading = useId()
  const { correct, answered, percent } = progress.subject
  if (percent === null) return null
  return (
    <section
      aria-labelledby={heading}
      className="flex flex-col gap-3 rounded-md border border-slate-200 bg-white p-4"
    >
      <h2 id={heading} className="text-lg font-semibold">
        {text.title}
      </h2>
      <p className="text-sm text-slate-600">{text.explanation}</p>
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
        <p className="text-sm text-slate-600">{text.fewAnswers}</p>
      ) : null}
    </section>
  )
}
