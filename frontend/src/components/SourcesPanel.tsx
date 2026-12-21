import { useId } from 'react'
import { strings } from '../lib/strings.es'
import { PANEL } from '../lib/styles'
import type { Message } from '../types/api'
import { SourcesBlock } from './SourcesBlock'

interface SourcesPanelProps {
  /**
   * The answer whose sources are shown, and its place among the answers; `null` when none has any,
   * `undefined` while the conversation is not known yet.
   */
  shown: { message: Message; number: number } | null | undefined
}

const text = strings.chat.sources

/** The sources of one answer beside the conversation (wide screens). */
export function SourcesPanel({ shown }: SourcesPanelProps) {
  const headingId = useId()
  return (
    <section
      aria-labelledby={headingId}
      className={`${PANEL} flex flex-col gap-2 xl:sticky xl:top-4 xl:max-h-[calc(100vh-2rem)] xl:self-start xl:overflow-y-auto`}
    >
      <h2 id={headingId} className="text-lg font-semibold">
        {text.panel}
      </h2>
      {shown === undefined ? null : shown === null ? (
        <p className="text-sm text-ink-muted">{text.none}</p>
      ) : (
        <>
          <p className="text-sm text-ink-muted">{text.of(shown.number)}</p>
          <SourcesBlock
            // A new answer starts with its disclosures closed.
            key={shown.number}
            sources={shown.message.sources}
            attribution={shown.message.attribution}
            open
          />
        </>
      )}
    </section>
  )
}
