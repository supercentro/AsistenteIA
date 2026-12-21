import { strings } from '../lib/strings.es'
import type { ActivityResponse } from '../types/api'
import { InsufficientData } from './InsufficientData'

const text = strings.activity

interface CitedDocumentsTableProps {
  documents: ActivityResponse['documents']
}

/** Citation counts per document; the file name is plain text and the identifier is not shown. */
export function CitedDocumentsTable({ documents }: CitedDocumentsTableProps) {
  return (
    <div className="flex flex-col gap-2">
      <table className="w-full border-collapse text-left">
        <caption className="mb-2 text-left text-base font-semibold">
          {text.documents.caption}
        </caption>
        <thead>
          <tr className="border-b border-line bg-head text-sm text-ink-muted">
            <th scope="col" className="px-3 py-2 font-medium">
              {text.documents.name}
            </th>
            <th scope="col" className="px-3 py-2 font-medium">
              {text.documents.cited}
            </th>
          </tr>
        </thead>
        <tbody>
          {documents.map((document, index) => (
            <tr
              key={`${document.document_id ?? 'deleted'}-${index}`}
              className="border-b border-line"
            >
              <td className="px-3 py-2 break-all">
                <bdi>{document.filename}</bdi>
              </td>
              <td className="px-3 py-2 tabular-nums">
                {document.cited_appearances === null ? (
                  <InsufficientData />
                ) : (
                  document.cited_appearances
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="text-sm text-ink-muted">{text.documents.note}</p>
    </div>
  )
}
