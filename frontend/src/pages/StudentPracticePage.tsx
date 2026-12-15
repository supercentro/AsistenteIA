import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Button } from '../components/Button'
import { EmptyState } from '../components/EmptyState'
import { ErrorState } from '../components/ErrorState'
import { LoadingState } from '../components/LoadingState'
import { PracticeSourceList } from '../components/PracticeSourceList'
import { PracticeSummaryPanel } from '../components/PracticeSummaryPanel'
import { useFocusOnMount } from '../hooks/useFocusOnMount'
import { useSession } from '../hooks/useSession'
import { usePracticeDocuments, usePracticeQuestions } from '../hooks/useStudentPractice'
import { ApiError, messageFor } from '../lib/apiError'
import { summarizePractice } from '../lib/practiceSummary'
import { strings } from '../lib/strings.es'
import type { StudentPracticeQuestion } from '../types/api'
import ForbiddenPage from './ForbiddenPage'

const text = strings.studentPractice

export default function StudentPracticePage() {
  const { subjectId = '', documentId } = useParams()
  const { user } = useSession()
  const userId = user?.id ?? ''
  if (documentId === undefined) {
    return <Documents key={subjectId} userId={userId} subjectId={subjectId} />
  }
  return (
    <Run
      key={`${subjectId}/${documentId}`}
      userId={userId}
      subjectId={subjectId}
      documentId={documentId}
    />
  )
}

function Unavailable({ body }: { body: string }) {
  const heading = useFocusOnMount<HTMLHeadingElement>()
  return (
    <section className="flex flex-col items-start gap-3">
      <h1 ref={heading} tabIndex={-1} className="text-2xl font-bold">
        {text.unavailable.title}
      </h1>
      <p className="text-slate-600">{body}</p>
      <Link className="text-sm text-slate-900 underline" to="/subjects">
        {text.backToSubjects}
      </Link>
    </section>
  )
}

interface UnreadProps {
  error: Error | null
  /** What a 404 means on this screen. */
  missing: string
  retry: () => void
}

/** What a read that did not bring data shows. */
function Unread({ error, missing, retry }: UnreadProps) {
  const failure = error instanceof ApiError ? error : null
  // A 401 ends the session and a missing consent re-opens its screen: the router leaves the page.
  if (!error || failure?.status === 401 || failure?.code === 'CONSENT_REQUIRED') {
    return <LoadingState label={text.loading} />
  }
  if (failure?.status === 403) return <ForbiddenPage />
  if (failure?.status === 404) return <Unavailable body={missing} />
  return (
    <ErrorState message={failure ? messageFor(failure) : strings.errors.unknown} onRetry={retry} />
  )
}

function Heading({ title }: { title: string }) {
  const heading = useFocusOnMount<HTMLHeadingElement>()
  return (
    <>
      <h1 ref={heading} tabIndex={-1} className="break-words text-2xl font-bold">
        {title}
      </h1>
      <p className="text-sm text-slate-600">{text.notice}</p>
    </>
  )
}

interface Ids {
  userId: string
  subjectId: string
}

function Documents({ userId, subjectId }: Ids) {
  const query = usePracticeDocuments(userId, subjectId)
  if (!query.data) {
    return (
      <Unread
        error={query.error}
        missing={text.unavailable.subject}
        retry={() => void query.refetch()}
      />
    )
  }
  return (
    <div className="flex flex-col gap-4">
      <Heading title={text.title} />
      {query.data.items.length === 0 ? (
        <EmptyState message={text.empty} />
      ) : (
        <ul aria-label={text.listLabel} className="flex flex-col gap-3">
          {query.data.items.map((item) => (
            <li key={item.document_id} className="rounded-md border border-slate-200 bg-white p-4">
              <Link
                className="break-words underline [overflow-wrap:anywhere]"
                to={`/subjects/${subjectId}/practice/${item.document_id}`}
              >
                {text.document(item.filename)}
              </Link>
              <p className="text-sm text-slate-600">{text.count(item.question_count)}</p>
            </li>
          ))}
        </ul>
      )}
      <Link className="text-sm underline" to="/subjects">
        {text.backToSubjects}
      </Link>
    </div>
  )
}

function Run({ userId, subjectId, documentId }: Ids & { documentId: string }) {
  const query = usePracticeQuestions(userId, subjectId, documentId)
  if (!query.data) {
    return (
      <Unread
        error={query.error}
        missing={text.unavailable.body}
        retry={() => void query.refetch()}
      />
    )
  }
  return (
    <div className="flex flex-col gap-4">
      <Heading title={text.runTitle(query.data.filename)} />
      <Practice questions={query.data.items} />
      <Link className="text-sm underline" to={`/subjects/${subjectId}/practice`}>
        {text.back}
      </Link>
    </div>
  )
}

/** The answers live here and nowhere else: leaving the page forgets them. */
function Practice({ questions }: { questions: StudentPracticeQuestion[] }) {
  const [position, setPosition] = useState(0)
  const [answers, setAnswers] = useState<ReadonlyMap<string, number>>(new Map())
  const [chosen, setChosen] = useState<number | null>(null)
  const heading = useRef<HTMLHeadingElement>(null)
  const forward = useRef<HTMLButtonElement>(null)
  const result = useRef<HTMLHeadingElement>(null)
  // Grows with every move to another question, so that the focus follows it.
  const [step, setStep] = useState(0)

  const question = questions[position]
  const checked = question !== undefined && answers.has(question.id)
  const last = position === questions.length - 1
  const summary = summarizePractice(questions, answers)

  // The button that was pressed disappears: the focus goes to the next thing to do.
  // On the last question the next thing is to read the result: restarting with a second Enter
  // would throw the visit away.
  useEffect(() => {
    if (checked) (last ? result : forward).current?.focus()
  }, [checked, last])
  useEffect(() => {
    if (step > 0) heading.current?.focus()
  }, [step])

  if (question === undefined) return <EmptyState message={text.empty} />

  const submit = (event: FormEvent) => {
    event.preventDefault()
    if (chosen !== null && !checked) setAnswers(new Map(answers).set(question.id, chosen))
  }
  const go = (next: number) => {
    setStep((value) => value + 1)
    setPosition(next)
    setChosen(null)
  }
  const restart = () => {
    go(0)
    setAnswers(new Map())
  }
  const right = checked && answers.get(question.id) === question.correct_option

  return (
    <>
      <section className="flex flex-col gap-3 rounded-md border border-slate-200 bg-white p-4">
        <h2 ref={heading} tabIndex={-1} className="font-semibold">
          {text.heading(position + 1, questions.length)}
        </h2>
        <form onSubmit={submit} className="flex flex-col gap-3">
          <fieldset disabled={checked} className="flex min-w-0 flex-col gap-2">
            <legend className="mb-2 break-words [overflow-wrap:anywhere]">{question.text}</legend>
            {question.options.map((option, index) => (
              <label key={`${question.id}-${index}`} className="flex items-start gap-2">
                <input
                  type="radio"
                  name={question.id}
                  className="mt-1"
                  checked={chosen === index}
                  onChange={() => setChosen(index)}
                />
                <span className="min-w-0 break-words [overflow-wrap:anywhere]">{option}</span>
              </label>
            ))}
          </fieldset>
          {checked ? null : (
            <Button type="submit" className="self-start" disabled={chosen === null}>
              {text.check}
            </Button>
          )}
        </form>
        <div role="status" className="break-words font-medium [overflow-wrap:anywhere]">
          {checked
            ? right
              ? text.right
              : text.wrong(question.options[question.correct_option] ?? '')
            : null}
        </div>
        {checked ? (
          <>
            <p className="whitespace-pre-line break-words [overflow-wrap:anywhere]">
              {question.explanation}
            </p>
            <h3 className="font-semibold">{text.sources}</h3>
            <PracticeSourceList sources={question.sources} />
            <Button
              ref={forward}
              variant="secondary"
              className="self-start"
              onClick={last ? restart : () => go(position + 1)}
            >
              {last ? text.restart : text.next}
            </Button>
          </>
        ) : null}
      </section>
      {summary.percent === null ? null : (
        <PracticeSummaryPanel ref={result} summary={{ ...summary, percent: summary.percent }} />
      )}
    </>
  )
}
