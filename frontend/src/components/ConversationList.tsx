import type { UseQueryResult } from '@tanstack/react-query'
import { useId, useRef, useState } from 'react'
import { flushSync } from 'react-dom'
import { useDeleteConversation } from '../hooks/useDeleteConversation'
import { ApiError, messageFor } from '../lib/apiError'
import { strings } from '../lib/strings.es'
import type { Conversation } from '../types/api'
import { Alert } from './Alert'
import { Button } from './Button'
import { ConfirmPanel } from './ConfirmPanel'
import { EmptyState } from './EmptyState'
import { Icon } from './icons'
import { ErrorState } from './ErrorState'
import { LoadingState } from './LoadingState'

interface ConversationListProps {
  userId: string
  subjectId: string
  conversations: UseQueryResult<Conversation[], Error>
  selectedId: string | null
  onSelect: (conversationId: string | null) => void
  /** A question is pending: the open conversation must not change until its answer arrives. */
  locked: boolean
}

const text = strings.chat.conversations

/** The student's conversations of this subject: open one, start a new one, delete one. */
export function ConversationList({
  userId,
  subjectId,
  conversations,
  selectedId,
  onSelect,
  locked,
}: ConversationListProps) {
  const removal = useDeleteConversation(userId, subjectId)
  const [goneNotice, setGoneNotice] = useState(false)
  const headingRef = useRef<HTMLHeadingElement>(null)
  // Narrow screens only: the control that expands the list is hidden from the `md` width up.
  const [expanded, setExpanded] = useState(false)
  const toggleRef = useRef<HTMLButtonElement>(null)
  const panelId = useId()
  // Only a list of conversations collapses: loading, empty and failed states are always visible.
  const collapsible = (conversations.data?.length ?? 0) > 0

  /** Choosing collapses the list; its control takes the focus of the button that disappears. */
  function choose(conversationId: string | null) {
    if (expanded) {
      setExpanded(false)
      toggleRef.current?.focus()
    }
    onSelect(conversationId)
  }

  function onRemove(conversationId: string) {
    if (removal.isPending) {
      return
    }
    setGoneNotice(false)
    removal.mutate(conversationId, {
      onSuccess: (result) => {
        // The outcome and the heading that takes the focus must be on screen.
        flushSync(() => setExpanded(true))
        setGoneNotice(result === 'gone')
        if (selectedId === conversationId) {
          onSelect(null)
        }
        headingRef.current?.focus()
      },
      onError: () => setExpanded(true),
    })
  }

  const error = conversations.error instanceof ApiError ? conversations.error : null
  let content
  if (conversations.isPending || error?.status === 401) {
    content = <LoadingState label={text.loading} />
  } else if (conversations.data === undefined) {
    content = (
      <ErrorState
        message={error ? messageFor(error) : strings.errors.unknown}
        onRetry={() => void conversations.refetch()}
      />
    )
  } else if (conversations.data.length === 0) {
    content = <EmptyState message={text.empty} />
  } else {
    content = (
      <ul aria-label={text.listLabel} className="flex flex-col gap-1">
        {conversations.data.map((item) => {
          const preview = item.last_message_preview || text.untitled(item.created_at)
          return (
            <li
              key={item.id}
              className="flex min-w-0 flex-wrap items-center gap-x-1 gap-y-2 [&>[role=group]]:min-w-0 [&>[role=group]]:basis-full"
            >
              <button
                type="button"
                aria-current={item.id === selectedId ? 'true' : undefined}
                disabled={locked}
                onClick={() => choose(item.id)}
                className="flex min-h-11 min-w-0 flex-1 items-center gap-2 rounded-control px-2 text-left text-sm break-words underline-offset-4 hover:underline focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent aria-[current=true]:bg-accent-soft aria-[current=true]:font-semibold"
              >
                <Icon name="chat" />
                <span className="line-clamp-2 min-w-0 [overflow-wrap:anywhere]">{preview}</span>
              </button>
              {removal.isError && removal.variables === item.id ? (
                <Alert variant="error">
                  {removal.error instanceof ApiError
                    ? messageFor(removal.error)
                    : strings.errors.unknown}
                </Alert>
              ) : null}
              <ConfirmPanel
                id={item.id}
                triggerLabel={text.remove.action(preview)}
                triggerIcon="remove"
                question={text.remove.question(preview)}
                body={text.remove.body}
                confirmLabel={text.remove.confirm}
                workingLabel={text.remove.working}
                cancelLabel={text.remove.cancel}
                pending={removal.isPending && removal.variables === item.id}
                busy={removal.isPending || locked}
                onConfirm={() => onRemove(item.id)}
              />
            </li>
          )
        })}
      </ul>
    )
  }

  return (
    <section
      aria-labelledby="conversations-heading"
      className="flex min-w-0 flex-col gap-3 md:self-start md:rounded-card md:border md:border-line md:bg-surface md:p-3"
    >
      {collapsible ? (
        <Button
          ref={toggleRef}
          variant="secondary"
          className="md:hidden"
          aria-expanded={expanded}
          aria-controls={panelId}
          onClick={() => setExpanded((value) => !value)}
        >
          {text.toggle}
        </Button>
      ) : null}
      <div
        id={panelId}
        className={`${collapsible && !expanded ? 'hidden focus-within:flex' : 'flex'} flex-col gap-3 md:flex`}
      >
        <div className="flex items-center justify-between gap-2">
          <h2
            id="conversations-heading"
            ref={headingRef}
            tabIndex={-1}
            className="text-base font-semibold focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent"
          >
            {text.heading}
          </h2>
          <Button
            variant="secondary"
            className="min-w-11 px-2!"
            title={text.new}
            disabled={locked}
            onClick={() => choose(null)}
          >
            <Icon name="plus" />
            <span className="sr-only">{text.new}</span>
          </Button>
        </div>
        {goneNotice ? <Alert variant="info">{text.gone}</Alert> : null}
        {content}
      </div>
    </section>
  )
}
