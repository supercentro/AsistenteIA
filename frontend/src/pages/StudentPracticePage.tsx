import { Breadcrumbs } from '../components/Breadcrumbs'
import { FocusHeading } from '../components/FocusHeading'
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Button } from '../components/Button'
import { EmptyState } from '../components/EmptyState'
import { PracticeSourceList } from '../components/PracticeSourceList'
import { PracticeSummaryPanel } from '../components/PracticeSummaryPanel'
import { PracticeUnread } from '../components/PracticeUnread'
import { SavePracticePanel } from '../components/SavePracticePanel'
import { useSession } from '../hooks/useSession'
import { usePracticeDocuments, usePracticeQuestions } from '../hooks/useStudentPractice'
import { practiceHistoryEnabled } from '../lib/features'
import { summarizePractice } from '../lib/practiceSummary'
import { strings } from '../lib/strings.es'
import type { StudentPracticeQuestion } from '../types/api'
import { CARD_GRID, PANEL, STANDALONE_LINK } from '../lib/styles'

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

function Heading({ title, crumbs }: { title: string; crumbs: ReactNode }) {
  return (
    <FocusHeading title={title} crumbs={crumbs}>
      <p className="max-w-[110ch] text-sm text-ink-muted">
        {practiceHistoryEnabled() ? text.noticeSaving : text.notice}
      </p>
    </FocusHeading>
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
      <PracticeUnread
        error={query.error}
        missing={text.unavailable.subject}
        retry={() => void query.refetch()}
      />
    )
  }
  return (
    <div className="flex flex-col gap-4">
      <Heading
        title={text.title}
        crumbs={<Breadcrumbs subjectId={subjectId} current={strings.nav.practice} />}
      />
      {query.data.items.length === 0 ? (
        <EmptyState message={text.empty} />
      ) : (
        <ul aria-label={text.listLabel} className={CARD_GRID}>
          {query.data.items.map((item) => (
            <li key={item.document_id} className={PANEL}>
              <Link
                className={STANDALONE_LINK}
                to={`/subjects/${subjectId}/practice/${item.document_id}`}
              >
                {text.document(item.filename)}
              </Link>
              <p className="text-sm text-ink-muted">{text.count(item.question_count)}</p>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

function Run({ userId, subjectId, documentId }: Ids & { documentId: string }) {
  const query = usePracticeQuestions(userId, subjectId, documentId)
  if (!query.data) {
    return (
      <PracticeUnread
        error={query.error}
        missing={text.unavailable.body}
        retry={() => void query.refetch()}
      />
    )
  }
  return (
    <div className="flex flex-col gap-4">
      <Heading
        title={text.runTitle(query.data.filename)}
        crumbs={
          <Breadcrumbs
            subjectId={subjectId}
            current={query.data.filename}
            via={[
              {
                to: `/subjects/${subjectId}/practice`,
                label: text.documentsCrumb,
                name: text.back,
              },
            ]}
          />
        }
      />
      <Practice
        questions={query.data.items}
        userId={userId}
        subjectId={subjectId}
        documentId={documentId}
      />
    </div>
  )
}

/** The answers live here: leaving the page forgets them unless the student saved the practice. */
function Practice({
  questions,
  userId,
  subjectId,
  documentId,
}: Ids & { documentId: string; questions: StudentPracticeQuestion[] }) {
  const [position, setPosition] = useState(0)
  const [answers, setAnswers] = useState<ReadonlyMap<string, number>>(new Map())
  const [chosen, setChosen] = useState<number | null>(null)
  const heading = useRef<HTMLHeadingElement>(null)
  const forward = useRef<HTMLButtonElement>(null)
  const result = useRef<HTMLHeadingElement>(null)
  // Grows with every move to another question, so that the focus follows it.
  const [step, setStep] = useState(0)
  // A saved practice does not change any more; starting again is a new one.
  const [saved, setSaved] = useState(false)
  const [saving, setSaving] = useState(false)
  const [run, setRun] = useState(0)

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
    setSaved(false)
    setRun((value) => value + 1)
  }
  const right = checked && answers.get(question.id) === question.correct_option

  return (
    <>
      <section className={`${PANEL} flex flex-col gap-3`}>
        <h2 ref={heading} tabIndex={-1} className="font-semibold">
          {text.heading(position + 1, questions.length)}
        </h2>
        <form onSubmit={submit} className="flex flex-col gap-3">
          <fieldset disabled={checked || saved || saving} className="flex min-w-0 flex-col gap-2">
            <legend className="mb-2 break-words [overflow-wrap:anywhere]">{question.text}</legend>
            {question.options.map((option, index) => (
              <label key={`${question.id}-${index}`} className="flex min-h-11 items-center gap-2">
                <input
                  type="radio"
                  name={question.id}
                  className="shrink-0"
                  checked={chosen === index}
                  onChange={() => setChosen(index)}
                />
                <span className="min-w-0 break-words [overflow-wrap:anywhere]">{option}</span>
              </label>
            ))}
          </fieldset>
          {checked || saved ? null : (
            <Button type="submit" className="self-start" disabled={chosen === null || saving}>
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
            {saved ? null : (
              <Button
                ref={forward}
                variant="secondary"
                className="self-start"
                disabled={saving}
                onClick={last ? restart : () => go(position + 1)}
              >
                {last ? text.restart : text.next}
              </Button>
            )}
          </>
        ) : null}
      </section>
      {summary.percent === null ? null : (
        <PracticeSummaryPanel ref={result} summary={{ ...summary, percent: summary.percent }} />
      )}
      {practiceHistoryEnabled() && summary.percent !== null ? (
        <SavePracticePanel
          key={run}
          userId={userId}
          subjectId={subjectId}
          documentId={documentId}
          questions={questions}
          answers={answers}
          onSaving={setSaving}
          onSaved={() => setSaved(true)}
          onRestart={restart}
        />
      ) : null}
    </>
  )
}
