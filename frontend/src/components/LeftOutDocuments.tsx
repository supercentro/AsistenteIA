import { formatDay } from '../lib/activityFormat'
import { strings } from '../lib/strings.es'
import type { TopicRankingResponse } from '../types/api'

const material = strings.topics.ranking

/** The documents the figures do not cover, or cover from a later week, by name and reason. */
export function LeftOutDocuments({ data }: { data: TopicRankingResponse }) {
  return (
    <>
      {data.restarted_documents.length > 0 ? (
        <section aria-labelledby="left-out-restarted" className="flex flex-col gap-2">
          <h2 id="left-out-restarted" className="text-lg font-semibold">
            {material.restartedHeading}
          </h2>
          <ul className="flex flex-col gap-1 text-sm [overflow-wrap:anywhere]">
            {data.restarted_documents.map((item) => (
              <li key={item.document_id}>
                {material.restartedItem(item.filename, formatDay(item.counting_from))}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      {data.documents_without_topics.length > 0 ? (
        <section aria-labelledby="left-out-without" className="flex flex-col gap-2">
          <h2 id="left-out-without" className="text-lg font-semibold">
            {material.withoutHeading}
          </h2>
          <ul className="flex flex-col gap-2 text-sm [overflow-wrap:anywhere]">
            {data.documents_without_topics.map((item) => (
              <li key={item.document_id} className="flex flex-col">
                <bdi className="font-medium">{item.filename}</bdi>
                <span className="text-slate-600">{material.reasons[item.reason]}</span>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </>
  )
}
