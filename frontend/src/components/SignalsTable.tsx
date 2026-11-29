import { formatDay } from '../lib/activityFormat'
import { strings } from '../lib/strings.es'
import type { LearningSignalsResponse } from '../types/api'

const text = strings.signals
const material = strings.topics.ranking

/** A plain table in the order of the API: no bar, no colour and nothing that ranks the topics. */
export function SignalsTable({ topics }: { topics: LearningSignalsResponse['topics'] }) {
  return (
    <table className="w-full table-fixed border-collapse text-left text-sm">
      <caption className="mb-2 text-left text-lg font-semibold">{text.caption}</caption>
      <thead>
        <tr className="border-b border-slate-300 text-slate-600">
          <th scope="col" className="py-1 pr-2 font-normal [overflow-wrap:anywhere]">
            {text.topic}
          </th>
          <th scope="col" className="w-24 py-1 pr-2 font-normal [overflow-wrap:anywhere]">
            {text.asked}
          </th>
          <th scope="col" className="w-24 py-1 font-normal [overflow-wrap:anywhere]">
            {text.withSignal}
          </th>
        </tr>
      </thead>
      <tbody>
        {topics.map((topic) => (
          <tr key={topic.topic_id} className="border-b border-slate-200 align-top">
            <th scope="row" className="py-2 pr-2 font-medium [overflow-wrap:anywhere]">
              <bdi>{topic.title}</bdi>
              <span className="block font-normal text-slate-600">
                <bdi>{topic.filename}</bdi>
              </span>
              <span className="block font-normal text-slate-600">
                {material.pages(topic.start_page, topic.end_page)}
              </span>
              <span className="block font-normal text-slate-600">
                {material.since(formatDay(topic.counted_since))}
              </span>
            </th>
            <td className="py-2 pr-2 tabular-nums">{topic.students_asked}</td>
            <td className="py-2 tabular-nums">{topic.students_with_signal}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
