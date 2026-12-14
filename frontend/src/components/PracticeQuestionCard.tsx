import { useState } from 'react'
import { strings } from '../lib/strings.es'
import type { PracticeQuestion, PracticeQuestionEdit } from '../types/api'
import { Button } from './Button'
import { ConfirmPanel } from './ConfirmPanel'
import { PracticeQuestionForm } from './PracticeQuestionForm'

const text = strings.practice

interface Props {
  question: PracticeQuestion
  number: number
  /** Some write is in flight: no other one may be started. */
  busy: boolean
  saving: boolean
  deleting: boolean
  onPublished: (published: boolean) => void
  onSave: (body: PracticeQuestionEdit, done: () => void) => void
  onDelete: () => void
}

/** One question with everything needed to review it. Text is rendered as text, never as markup. */
export function PracticeQuestionCard({
  question,
  number,
  busy,
  saving,
  deleting,
  onPublished,
  onSave,
  onDelete,
}: Props) {
  const [editing, setEditing] = useState(false)
  const published = question.state === 'published'
  const topic = question.topic

  return (
    <li className="flex flex-col gap-3 rounded-md border border-slate-200 bg-white p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="font-bold">{text.heading(number)}</h2>
        <p className="text-sm font-semibold">{text.states[question.state]}</p>
      </div>
      {editing ? (
        <PracticeQuestionForm
          // A newer version replaces what the form held: nothing is overwritten unseen.
          key={question.revision}
          question={question}
          saving={saving}
          busy={busy}
          onSave={(body) => onSave(body, () => setEditing(false))}
          onCancel={() => setEditing(false)}
        />
      ) : (
        <>
          <p className="break-words font-medium">
            <bdi>{question.text}</bdi>
          </p>
          <ol className="list-[lower-alpha] pl-6">
            {question.options.map((option, index) => (
              <li key={index} className="break-words">
                <bdi>{option}</bdi>
                {index === question.correct_option ? (
                  <strong className="ml-2 text-green-800">{text.correct}</strong>
                ) : null}
              </li>
            ))}
          </ol>
          <p className="break-words text-sm text-slate-700">
            <bdi>{question.explanation}</bdi>
          </p>
          {topic ? (
            <p className="break-words text-sm text-slate-600">
              {text.fromTopic(topic.title, topic.start_page, topic.end_page)}
            </p>
          ) : null}
          <details className="text-sm">
            <summary className="min-h-11 cursor-pointer py-3">
              {text.sources(question.sources.length)}
            </summary>
            <ul className="flex flex-col gap-2">
              {question.sources.map((source, index) => (
                <li key={index} className="break-words rounded border border-slate-200 p-2">
                  {source.page_number !== null ? (
                    <p className="font-semibold">{text.page(source.page_number)}</p>
                  ) : null}
                  <p>
                    <bdi>{source.snippet}</bdi>
                  </p>
                </li>
              ))}
            </ul>
          </details>
          <div className="flex flex-wrap gap-2">
            <Button disabled={busy} onClick={() => onPublished(!published)}>
              {published ? text.unpublish(number) : text.publish(number)}
            </Button>
            <Button variant="secondary" disabled={busy} onClick={() => setEditing(true)}>
              {text.edit(number)}
            </Button>
          </div>
          <ConfirmPanel
            id={question.id}
            triggerLabel={text.remove.action(number)}
            question={text.remove.confirmQuestion(number)}
            body={text.remove.confirmBody}
            confirmLabel={text.remove.confirm}
            workingLabel={text.remove.working}
            cancelLabel={text.cancel}
            pending={deleting}
            busy={busy}
            onConfirm={onDelete}
          />
        </>
      )}
    </li>
  )
}
