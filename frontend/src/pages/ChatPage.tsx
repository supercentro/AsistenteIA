import { useQueryClient } from '@tanstack/react-query'
import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Breadcrumbs } from '../components/Breadcrumbs'
import { ChatThread, answerNumber } from '../components/ChatThread'
import { ChatUnavailable } from '../components/ChatUnavailable'
import { ConversationList } from '../components/ConversationList'
import { ErrorState } from '../components/ErrorState'
import { LoadingState } from '../components/LoadingState'
import { PageHeader } from '../components/PageHeader'
import { PreferencesPanel } from '../components/PreferencesPanel'
import { QuestionBox } from '../components/QuestionBox'
import { SourcesPanel } from '../components/SourcesPanel'
import { useAskQuestion } from '../hooks/useAskQuestion'
import { useConversations } from '../hooks/useConversations'
import { useMediaQuery } from '../hooks/useMediaQuery'
import { useMessages } from '../hooks/useMessages'
import { useSession } from '../hooks/useSession'
import { useSubject } from '../hooks/useSubject'
import { ApiError, messageFor } from '../lib/apiError'
import { strings } from '../lib/strings.es'
import { TEXT_LINK } from '../lib/styles'

const text = strings.chat

/** From this width the sources have their own column. */
const WIDE = '(min-width: 1280px)'

/** One page per subject: the key drops the state of the previous subject when the route changes. */
export default function ChatPage() {
  const { subjectId = '' } = useParams()
  return <ChatContent key={subjectId} subjectId={subjectId} />
}

function ChatContent({ subjectId }: { subjectId: string }) {
  const { user } = useSession()
  const userId = user?.id ?? ''
  const subject = useSubject(userId, subjectId)
  const conversations = useConversations(userId, subjectId)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const messages = useMessages(userId, selectedId)
  const ask = useAskQuestion(userId, subjectId)
  const [unavailable, setUnavailable] = useState(false)
  const [conversationGone, setConversationGone] = useState(false)
  const wide = useMediaQuery(WIDE)
  // The message whose sources the student asked for; `null` follows the latest answer.
  const [chosen, setChosen] = useState<number | null>(null)
  // A resize across the breakpoint removes the focused source: the focus goes to the thread.
  const conversationColumn = useRef<HTMLDivElement>(null)
  const lastFocused = useRef<Element | null>(null)
  useEffect(() => {
    const last = lastFocused.current
    if (last && !last.isConnected && document.activeElement === document.body) {
      conversationColumn.current?.querySelector<HTMLElement>('[role="log"]')?.focus()
    }
  }, [wide])
  const queryClient = useQueryClient()
  const messagesGone =
    messages.error instanceof ApiError &&
    (messages.error.status === 404 || messages.error.status === 403)
  const threadGone = messagesGone || conversationGone
  useEffect(() => {
    if (threadGone) {
      void queryClient.invalidateQueries({ queryKey: ['conversations', userId, subjectId] })
    }
  }, [threadGone, queryClient, userId, subjectId, selectedId])

  const statuses = [subject.error, conversations.error]
    .filter((error): error is ApiError => error instanceof ApiError)
    .map((error) => error.status)
  if (unavailable || statuses.includes(403) || statuses.includes(404) || statuses.includes(422)) {
    return <ChatUnavailable />
  }

  const subjectError = subject.error instanceof ApiError ? subject.error : null
  if (subject.isPending || subjectError?.status === 401) {
    return <LoadingState label={text.loading} />
  }
  if (subject.data === undefined) {
    return (
      <ErrorState
        message={subjectError ? messageFor(subjectError) : strings.errors.unknown}
        onRetry={() => void subject.refetch()}
      />
    )
  }

  const pendingQuestion = ask.isPending && ask.variables ? ask.variables.message : null
  const thread = threadGone ? [] : (messages.data ?? [])
  const latest = thread.reduce(
    (found, message, index) => (message.sources.length > 0 ? index : found),
    -1,
  )
  const shownIndex = chosen !== null && thread[chosen]?.sources.length ? chosen : latest
  const shown = thread[shownIndex]

  return (
    <div className="flex flex-col gap-3">
      <PageHeader title={subject.data.name} crumbs={<Breadcrumbs subjectId={subjectId} />}>
        <p className="text-xs text-ink-muted">
          {text.notice}{' '}
          <Link className={TEXT_LINK} to="/privacy" target="_blank" rel="noopener noreferrer">
            {text.policyLink}
          </Link>
        </p>
      </PageHeader>
      <div
        onFocus={(event) => {
          lastFocused.current = event.target
        }}
        className="grid grid-cols-1 gap-4 md:grid-cols-[17rem_minmax(0,1fr)] xl:grid-cols-[17rem_minmax(0,1fr)_minmax(18rem,24rem)] xl:grid-rows-[auto_1fr] xl:gap-y-0"
      >
        {/* Above the thread below 1280 px; on top of the side column from there. */}
        <div className="min-w-0 empty:hidden md:col-span-2 xl:col-span-1 xl:col-start-3 xl:row-start-1 xl:not-empty:mb-3">
          <PreferencesPanel subjectId={subjectId} />
        </div>
        <div className="min-w-0 xl:col-start-1 xl:row-span-2 xl:row-start-1">
          <ConversationList
            userId={userId}
            subjectId={subjectId}
            conversations={conversations}
            selectedId={selectedId}
            onSelect={(conversationId) => {
              setConversationGone(false)
              setChosen(null)
              setSelectedId(conversationId)
            }}
            locked={ask.isPending}
          />
        </div>
        <div
          ref={conversationColumn}
          className="flex min-w-0 flex-col gap-4 xl:col-start-2 xl:row-span-2 xl:row-start-1 xl:min-h-[calc(100vh-11rem)] xl:self-start"
        >
          {threadGone ? (
            <p role="alert" className="text-ink-muted">
              {text.conversations.messagesUnavailable}
            </p>
          ) : (
            <ChatThread
              messages={messages.data ?? []}
              pendingQuestion={pendingQuestion}
              panel={wide ? { shown: shown ? shownIndex : null, onShow: setChosen } : undefined}
            />
          )}
          <QuestionBox
            conversationId={threadGone ? null : selectedId}
            ask={ask}
            onAnswered={(conversationId) => {
              setConversationGone(false)
              setSelectedId(conversationId)
            }}
            onUnavailable={() => setUnavailable(true)}
            onConversationGone={() => {
              setConversationGone(true)
              setChosen(null)
              setSelectedId(null)
            }}
          />
        </div>
        {wide ? (
          <div className="min-w-0 xl:col-start-3 xl:row-start-2">
            <SourcesPanel
              // Another conversation starts with its disclosures closed.
              key={selectedId ?? 'new'}
              shown={
                shown
                  ? { message: shown, number: answerNumber(thread, shownIndex) }
                  : selectedId === null || threadGone || messages.data !== undefined
                    ? null
                    : undefined
              }
            />
          </div>
        ) : null}
      </div>
    </div>
  )
}
