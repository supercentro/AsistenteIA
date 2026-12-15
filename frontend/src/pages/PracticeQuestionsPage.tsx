import { useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Alert } from '../components/Alert'
import { Button } from '../components/Button'
import { ErrorState } from '../components/ErrorState'
import { LoadingState } from '../components/LoadingState'
import { PracticeQuestionCard } from '../components/PracticeQuestionCard'
import { useDocuments } from '../hooks/useDocuments'
import { useFocusOnMount } from '../hooks/useFocusOnMount'
import { usePracticeActions, usePracticeBank } from '../hooks/usePractice'
import { useSession } from '../hooks/useSession'
import { ApiError, messageFor } from '../lib/apiError'
import { studentPracticeEnabled } from '../lib/features'
import { strings } from '../lib/strings.es'
import type { PracticeQuestionList } from '../types/api'
import ForbiddenPage from './ForbiddenPage'

const text = strings.practice
const COUNTS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

export default function PracticeQuestionsPage() {
  const { subjectId = '', documentId = '' } = useParams()
  return <Content key={documentId} subjectId={subjectId} documentId={documentId} />
}

interface Ids {
  subjectId: string
  documentId: string
}

function failureText(error: Error | null): string | null {
  if (!error) return null
  if (!(error instanceof ApiError)) return strings.errors.unknown
  if (error.practiceReason) return text.errors[error.practiceReason]
  return messageFor(error, {
    LLM_INVALID_OUTPUT: text.errors.invalidOutput,
    LLM_BLOCKED: text.errors.blocked,
  })
}

function Content({ subjectId, documentId }: Ids) {
  const { user } = useSession()
  const ids = { userId: user?.id ?? '', subjectId, documentId }
  const query = usePracticeBank(ids)
  const error = query.error instanceof ApiError ? query.error : null

  if (error?.status === 403) return <ForbiddenPage />
  if (error?.status === 404) {
    return (
      <section className="flex flex-col items-start gap-3">
        <h1 className="text-2xl font-bold">{strings.materials.notFound.title}</h1>
        <p className="text-slate-600">{strings.materials.notFound.body}</p>
        <Link className="text-sm text-slate-900 underline" to="/subjects">
          {strings.materials.back}
        </Link>
      </section>
    )
  }
  if (query.isPending || error?.status === 401) return <LoadingState label={text.loading} />
  if (query.data === undefined) {
    return (
      <ErrorState
        message={error ? messageFor(error) : strings.errors.unknown}
        onRetry={() => void query.refetch()}
      />
    )
  }
  return <Bank {...ids} bank={query.data} reload={() => void query.refetch()} />
}

interface BankProps extends Ids {
  userId: string
  bank: PracticeQuestionList
  reload: () => void
}

function Bank({ userId, subjectId, documentId, bank, reload }: BankProps) {
  const heading = useFocusOnMount<HTMLHeadingElement>()
  const documents = useDocuments(userId, subjectId)
  const filename = documents.data?.find((item) => item.id === documentId)?.filename
  const actions = usePracticeActions({ userId, subjectId, documentId })
  const [count, setCount] = useState(5)
  const [topic, setTopic] = useState('')
  const { generate, edit, setPublished, remove } = actions
  const writes = [generate, edit, setPublished, remove]
  const busy = writes.some((write) => write.isPending)
  const failed = writes.find((write) => write.error)?.error ?? null
  const stale = failed instanceof ApiError && failed.practiceReason === 'stale'
  // A write in flight is never forgotten: it keeps the other controls disabled.
  const clear = () => writes.forEach((write) => (write.isPending ? undefined : write.reset()))

  function submit(event: FormEvent) {
    event.preventDefault()
    clear()
    generate.mutate({ count, ...(topic ? { topic_id: topic } : {}) })
  }

  return (
    <div className="flex flex-col gap-5">
      <Link className="text-sm text-slate-900 underline" to={`/subjects/${subjectId}`}>
        {text.back}
      </Link>
      <header className="flex flex-col gap-1">
        <h1 ref={heading} tabIndex={-1} className="text-2xl font-bold">
          {text.title}
        </h1>
        {filename ? (
          <p className="break-words text-slate-600">
            <bdi>{filename}</bdi>
          </p>
        ) : null}
      </header>
      <p className="rounded-md border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900">
        {studentPracticeEnabled() ? text.noticeStudents : text.notice}
      </p>
      <form onSubmit={submit} className="flex flex-wrap items-end gap-3">
        <label className="flex flex-col gap-1 text-sm font-medium">
          {text.count}
          <select
            className="min-h-11 rounded-md border border-slate-300 bg-white px-3"
            value={count}
            onChange={(event) => setCount(Number(event.target.value))}
          >
            {COUNTS.map((value) => (
              <option key={value} value={value}>
                {value}
              </option>
            ))}
          </select>
        </label>
        {bank.topics.length > 0 ? (
          <label className="flex min-w-0 flex-col gap-1 text-sm font-medium">
            {text.topic}
            <select
              className="min-h-11 max-w-full rounded-md border border-slate-300 bg-white px-3"
              value={topic}
              onChange={(event) => setTopic(event.target.value)}
            >
              <option value="">{text.wholeDocument}</option>
              {bank.topics.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.title}
                </option>
              ))}
            </select>
          </label>
        ) : null}
        <Button type="submit" pending={generate.isPending} disabled={busy}>
          {generate.isPending ? text.generating : text.generate}
        </Button>
      </form>
      <p role="status" className="text-sm font-medium text-slate-900">
        {generate.data
          ? text.generated(
              generate.data.items.length,
              generate.data.discarded,
              generate.data.duplicates,
            )
          : ''}
      </p>
      {failed ? <Alert variant="error">{failureText(failed)}</Alert> : null}
      {stale ? (
        <div>
          <Button
            variant="secondary"
            onClick={() => {
              clear()
              reload()
              heading.current?.focus()
            }}
          >
            {text.reload}
          </Button>
        </div>
      ) : null}
      {bank.items.length === 0 ? (
        <p className="rounded-md border border-slate-300 bg-white p-4">{text.empty}</p>
      ) : (
        <ul aria-label={text.listLabel} className="flex flex-col gap-4">
          {bank.items.map((question, index) => (
            <PracticeQuestionCard
              key={question.id}
              question={question}
              number={index + 1}
              busy={busy}
              saving={edit.isPending && edit.variables?.id === question.id}
              deleting={remove.isPending && remove.variables?.id === question.id}
              onPublished={(published) => {
                clear()
                setPublished.mutate({ question, published })
              }}
              onSave={(body, done) => {
                clear()
                edit.mutate({ id: question.id, body }, { onSuccess: done })
              }}
              onDelete={() => {
                clear()
                remove.mutate(question, { onSuccess: () => heading.current?.focus() })
              }}
            />
          ))}
        </ul>
      )}
    </div>
  )
}
