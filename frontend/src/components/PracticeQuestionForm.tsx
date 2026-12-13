import { useEffect, useRef, useState, type FormEvent } from 'react'
import { strings } from '../lib/strings.es'
import type { PracticeQuestion, PracticeQuestionEdit } from '../types/api'
import { Alert } from './Alert'
import { Button } from './Button'
import { FormField } from './FormField'
import { TextAreaField } from './TextAreaField'

const text = strings.practice

interface Props {
  question: PracticeQuestion
  saving: boolean
  busy: boolean
  onSave: (body: PracticeQuestionEdit) => void
  onCancel: () => void
}

/** The server decides what is valid; here only an empty field is stopped. */
export function PracticeQuestionForm({ question, saving, busy, onSave, onCancel }: Props) {
  const [statement, setStatement] = useState(question.text)
  const [options, setOptions] = useState(question.options)
  const [correct, setCorrect] = useState(question.correct_option)
  const [explanation, setExplanation] = useState(question.explanation)
  const [incomplete, setIncomplete] = useState(false)
  const form = useRef<HTMLFormElement>(null)

  useEffect(() => {
    form.current?.querySelector('textarea')?.focus()
  }, [])

  function submit(event: FormEvent) {
    event.preventDefault()
    const empty = [statement, explanation, ...options].some((value) => value.trim() === '')
    setIncomplete(empty)
    if (empty) return
    onSave({
      revision: question.revision,
      text: statement,
      options,
      correct_option: correct,
      explanation,
    })
  }

  return (
    <form ref={form} onSubmit={submit} className="flex flex-col gap-3" noValidate>
      <p className="text-sm text-slate-600">{text.editNotice}</p>
      <TextAreaField
        name="text"
        label={text.fieldText}
        maxLength={500}
        value={statement}
        onChange={(event) => setStatement(event.target.value)}
      />
      {options.map((option, index) => (
        <div key={index} className="flex flex-col gap-1">
          <FormField
            name={`option-${index}`}
            label={text.option(index + 1)}
            maxLength={200}
            value={option}
            onChange={(event) =>
              setOptions(options.map((old, i) => (i === index ? event.target.value : old)))
            }
          />
          <label className="flex min-h-11 items-center gap-2 text-sm">
            <input
              type="radio"
              name={`correct-${question.id}`}
              checked={correct === index}
              onChange={() => setCorrect(index)}
            />
            {text.markCorrect(index + 1)}
          </label>
        </div>
      ))}
      <TextAreaField
        name="explanation"
        label={text.fieldExplanation}
        maxLength={1000}
        value={explanation}
        onChange={(event) => setExplanation(event.target.value)}
      />
      {incomplete ? <Alert variant="error">{text.errors.incomplete}</Alert> : null}
      <div className="flex flex-wrap gap-2">
        <Button type="submit" pending={saving} disabled={busy}>
          {text.save}
        </Button>
        <Button variant="secondary" disabled={saving} onClick={onCancel}>
          {text.cancel}
        </Button>
      </div>
    </form>
  )
}
