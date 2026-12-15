import { forwardRef, useId } from 'react'
import { ENOUGH_ANSWERS, type PracticeSummary } from '../lib/practiceSummary'
import { strings } from '../lib/strings.es'
import { PracticeSourceList } from './PracticeSourceList'

const text = strings.studentPractice.summary

/** Figures and review suggestions of this visit; nothing here is stored or sent. */
export const PracticeSummaryPanel = forwardRef<
  HTMLHeadingElement,
  { summary: PracticeSummary & { percent: number } }
>(function PracticeSummaryPanel({ summary }, title) {
  const heading = useId()
  const few = summary.topics.some((topic) => topic.answered < ENOUGH_ANSWERS)
  return (
    <section
      aria-labelledby={heading}
      className="flex flex-col gap-3 rounded-md border border-slate-200 bg-white p-4"
    >
      <h2 id={heading} ref={title} tabIndex={-1} className="text-lg font-semibold">
        {text.title}
      </h2>
      <ul className="flex flex-wrap gap-x-4 gap-y-1">
        <li>{text.answered(summary.answered)}</li>
        <li>{text.right(summary.right)}</li>
        <li>{text.wrong(summary.wrong)}</li>
        <li>{text.percent(summary.percent)}</li>
      </ul>
      {summary.wrong === 0 ? <p>{text.nothingToReview}</p> : null}
      {summary.topics.length > 0 ? (
        <>
          <h3 className="font-semibold">{text.topicsTitle}</h3>
          <ul className="flex flex-col gap-2">
            {summary.topics.map((topic) => (
              <li key={`${topic.start_page}-${topic.end_page}-${topic.title}`}>
                <p className="break-words [overflow-wrap:anywhere]">
                  {text.topic(
                    topic.title,
                    topic.start_page,
                    topic.end_page,
                    topic.wrong,
                    topic.answered,
                  )}
                </p>
                <p className="text-sm font-medium">
                  {topic.reinforce ? text.reinforce : text.look}
                </p>
              </li>
            ))}
          </ul>
          {few ? <p className="text-sm text-slate-600">{text.fewAnswers}</p> : null}
        </>
      ) : null}
      {summary.review.length > 0 ? (
        <>
          <h3 className="font-semibold">{text.reviewTitle}</h3>
          <PracticeSourceList sources={summary.review} />
        </>
      ) : null}
    </section>
  )
})
