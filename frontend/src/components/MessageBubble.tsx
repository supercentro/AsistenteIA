import { messageTime } from '../lib/messageTime'
import { strings } from '../lib/strings.es'
import { FOCUS_RING } from '../lib/styles'
import type { Message } from '../types/api'
import { Icon } from './icons'
import { SourcesBlock } from './SourcesBlock'

interface MessageBubbleProps {
  author: Message['role']
  content: string
  /** As the server gave it; empty or absent shows no time. */
  createdAt?: string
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
  createdAt = '',
  sources = [],
  attribution = null,
  pending = false,
  panel,
}: MessageBubbleProps) {
  const mine = author === 'user'
  const time = messageTime(createdAt)
  return (
    <div className="flex min-w-0 items-start gap-3" aria-busy={pending}>
      <span
        aria-hidden="true"
        className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${mine ? 'bg-head text-ink' : 'bg-accent text-on-accent'}`}
      >
        <Icon name={mine ? 'account' : 'assistant'} />
      </span>
      <div className="flex max-w-[90ch] min-w-0 flex-col items-start gap-1">
        <p className="flex flex-wrap items-baseline gap-x-2 text-sm font-semibold">
          {mine ? text.you : text.assistant}
          {time === null ? null : (
            <time dateTime={createdAt} className="text-xs font-normal text-ink-muted">
              {time}
            </time>
          )}
        </p>
        <div
          className={`max-w-full min-w-0 rounded-card px-4 py-2.5 ${mine ? 'border border-line bg-surface' : 'bg-accent-soft'}`}
        >
          <p className="break-words whitespace-pre-wrap">{content}</p>
          {mine || panel !== undefined ? null : (
            <SourcesBlock sources={sources} attribution={attribution} />
          )}
        </div>
        {!mine && panel !== undefined && sources.length > 0 ? (
          <button
            type="button"
            aria-pressed={panel.selected}
            onClick={panel.onShow}
            className={`min-h-11 rounded-control px-3 text-sm font-medium text-accent hover:bg-accent-soft aria-pressed:font-semibold aria-pressed:underline aria-pressed:underline-offset-4 ${FOCUS_RING}`}
          >
            {strings.chat.sources.show(panel.number)}
          </button>
        ) : null}
      </div>
    </div>
  )
}
