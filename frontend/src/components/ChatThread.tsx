import { strings } from '../lib/strings.es'
import type { Message } from '../types/api'
import { MessageBubble } from './MessageBubble'

interface ChatThreadProps {
  messages: readonly Message[]
  /** The question sent and not answered yet. */
  pendingQuestion: string | null
  /** Wide screens: sources are read in a side panel; `shown` is the message it shows. */
  panel?: { shown: number | null; onShow: (index: number) => void }
}

const text = strings.chat

/** The place of a message among the answers of the conversation, counted from one. */
export function answerNumber(messages: readonly Message[], index: number): number {
  return messages.slice(0, index + 1).filter((message) => message.role === 'assistant').length
}

/** The messages of the open conversation; new ones are announced politely by the log role. */
export function ChatThread({ messages, pendingQuestion, panel }: ChatThreadProps) {
  const empty = messages.length === 0 && pendingQuestion === null
  return (
    <div
      role="log"
      tabIndex={-1}
      aria-label={text.thread.label}
      aria-relevant="additions"
      className="flex min-h-40 flex-1 flex-col gap-4"
    >
      {empty ? <p className="text-ink-muted">{text.thread.empty}</p> : null}
      {messages.map((message, index) => (
        <MessageBubble
          // Append-only list: an index key keeps the question in place when its local id is replaced.
          key={index}
          author={message.role}
          content={message.content}
          createdAt={message.created_at}
          sources={message.sources}
          attribution={message.attribution}
          panel={
            panel && {
              number: answerNumber(messages, index),
              selected: panel.shown === index,
              onShow: () => panel.onShow(index),
            }
          }
        />
      ))}
      {pendingQuestion === null ? null : (
        <MessageBubble author="user" content={pendingQuestion} pending />
      )}
    </div>
  )
}
