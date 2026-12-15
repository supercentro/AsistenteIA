import { strings } from '../lib/strings.es'
import type { PracticeSource } from '../lib/practiceSummary'

/** Fragments of the material, as plain text. */
export function PracticeSourceList({ sources }: { sources: readonly PracticeSource[] }) {
  return (
    <ul className="flex flex-col gap-2 text-sm">
      {sources.map((source, index) => (
        <li key={index} className="rounded-md border border-slate-200 p-2">
          {source.page_number === null ? null : (
            <p className="font-medium">{strings.studentPractice.page(source.page_number)}</p>
          )}
          <p className="whitespace-pre-line break-words [overflow-wrap:anywhere]">
            {source.snippet}
          </p>
        </li>
      ))}
    </ul>
  )
}
