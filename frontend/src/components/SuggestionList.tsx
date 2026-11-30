import { formatDay } from '../lib/activityFormat'
import type { DifficultySuggestion, FrequencySuggestion } from '../lib/recommendations'
import { strings } from '../lib/strings.es'

const text = strings.recommendations
const material = strings.topics.ranking

type Suggestion = FrequencySuggestion | DifficultySuggestion

/** The three fixed texts of a suggestion: what to consider, its evidence and a practice idea. */
function wording(item: Suggestion): { suggestion: string; evidence: string; practice: string } {
  const { start_page: from, end_page: to } = item.topic
  if (item.basis === 'frequency') {
    return {
      suggestion: text.deepenText,
      evidence: text.deepenEvidence(item.topic.answers),
      practice: text.practiceInterest(from, to),
    }
  }
  return {
    suggestion: text.reinforceText,
    evidence: text.reinforceEvidence(item.topic.students_asked, item.topic.students_with_signal),
    practice: text.practiceDifficulty(from, to),
  }
}

/** A plain list: no number, bar or colour that could read as an order of importance. */
export function SuggestionList({ items }: { items: Suggestion[] }) {
  return (
    <ul className="flex flex-col gap-3">
      {items.map((item) => {
        const { topic } = item
        const words = wording(item)
        return (
          <li
            key={topic.topic_id}
            className="flex flex-col gap-1 rounded-md border border-slate-300 bg-white p-4 text-sm [overflow-wrap:anywhere]"
          >
            <h3 className="text-base font-semibold">
              <bdi>{topic.title}</bdi>
            </h3>
            <p className="text-slate-600">
              <bdi>{topic.filename}</bdi> · {material.pages(topic.start_page, topic.end_page)} ·{' '}
              {material.since(formatDay(topic.counted_since))}
            </p>
            <p className="font-medium">{words.suggestion}</p>
            <p>{words.evidence}</p>
            <p>{words.practice}</p>
          </li>
        )
      })}
    </ul>
  )
}
