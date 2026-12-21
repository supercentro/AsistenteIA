import { strings } from '../lib/strings.es'
import { FOCUS_RING } from '../lib/styles'
import type { Message } from '../types/api'
import { SourcesBlock } from './SourcesBlock'

interface MessageBubbleProps {
  author: Message['role']
  content: string
  sources?: readonly Message['sources'][number][]
  attribution?: Message['attribution']
  /** The question is on its way: it is shown as sent but not saved yet. */
  pending?: boolean
  /** Set when the sources are read in the side panel: the message offers to show them there. */
  panel?: { number: number; selected: boolean; onShow: () => void }
}

const text = strings.chat.thread

/** One message of the thread. Questions and answers are plain text, never markup. */
export function MessageBubble({
  author,
  content,
  sources = [],
  attribution = null,
  pending = false,
  panel,
}: MessageBubbleProps) {
  const mine = author === 'user'
  return (
    <div
      className={`flex flex-col gap-1 rounded-card p-3 ${mine ? 'bg-accent-soft' : 'border border-line bg-surface'}`}
      aria-busy={pending}
    >
      <p className="text-xs font-semibold text-ink-muted">{mine ? text.you : text.assistant}</p>
      <p className="whitespace-pre-wrap break-words">{content}</p>
      {mine ? null : panel === undefined ? (
        <SourcesBlock sources={sources} attribution={attribution} />
      ) : sources.length > 0 ? (
        <button
          type="button"
          aria-pressed={panel.selected}
          onClick={panel.onShow}
          className={`min-h-11 self-start rounded-control px-3 text-sm font-medium text-accent hover:bg-accent-soft aria-pressed:bg-accent-soft aria-pressed:font-semibold ${FOCUS_RING}`}
        >
          {strings.chat.sources.show(panel.number)}
        </button>
      ) : null}
    </div>
  )
}
