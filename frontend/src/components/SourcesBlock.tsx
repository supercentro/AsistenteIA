import { useId } from 'react'
import { strings } from '../lib/strings.es'
import type { Source, SourceAttribution } from '../types/api'
import { Icon } from './icons'

interface SourcesBlockProps {
  sources: readonly Source[]
  /** Absent or null (an older server): the sources are shown as retrieved material. */
  attribution?: SourceAttribution | null
  /** The side panel: the snippets of cited sources are read without opening anything. */
  open?: boolean
}

const text = strings.chat.sources

/**
 * The fragments the backend associates with an answer, as it gives them. Sources the answer cited
 * show the marker number of the text; sources that were only retrieved are shown apart and
 * collapsed, with no number. Nothing here says that a source proves or supports a statement
 * (TD-062).
 */
export function SourcesBlock({ sources, attribution = null, open = false }: SourcesBlockProps) {
  const labelId = useId()
  if (sources.length === 0) {
    return null
  }
  const cited = attribution === 'cited'
  const list = (
    <ul className="flex flex-col gap-1">
      {sources.map((source, index) => (
        <li
          key={`${source.rank}-${index}`}
          // The bar is the mark of a cited fragment; the marker number says it too.
          className={`rounded-control border border-line px-3 py-2 text-sm ${cited && !open ? 'border-l-4 border-l-accent' : ''}`}
        >
          <p className="flex items-start gap-2 font-medium">
            <span aria-hidden="true" className="text-ink-muted">
              <Icon name="file" />
            </span>
            <span className="min-w-0 break-words">
              {cited ? (
                <span className="font-semibold text-accent">{text.marker(source.rank)} </span>
              ) : null}
              <bdi>{source.filename}</bdi>
              {source.page_number !== null && source.page_number !== undefined ? (
                <span className="block text-xs font-normal text-ink-muted">
                  {text.page(source.page_number)}
                </span>
              ) : null}
            </span>
          </p>
          {open && cited ? (
            <p className="mt-2 rounded-control border-l-4 border-l-accent bg-head px-3 py-2 break-words whitespace-pre-wrap">
              {source.snippet}
            </p>
          ) : (
            <details>
              <summary className="min-h-11 cursor-pointer py-3.5 text-xs text-ink-muted focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent">
                {text.snippet}
              </summary>
              <p className="break-words whitespace-pre-wrap text-ink-muted">{source.snippet}</p>
            </details>
          )}
        </li>
      ))}
    </ul>
  )
  return (
    <div role="group" aria-labelledby={labelId} className="mt-2 flex flex-col gap-1">
      {cited ? (
        <>
          <p id={labelId} className="text-xs font-semibold text-ink-muted">
            {text.cited}
          </p>
          {list}
        </>
      ) : (
        <details>
          <summary
            id={labelId}
            className="min-h-11 cursor-pointer py-3.5 text-xs font-semibold text-ink-muted focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent"
          >
            {text.retrieved}
          </summary>
          <div className="mt-1">{list}</div>
        </details>
      )}
      <p className="text-xs text-ink-muted">{text.note}</p>
    </div>
  )
}
