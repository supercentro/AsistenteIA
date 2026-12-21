import { useEffect, useId, useRef, useState, type DragEvent, type FormEvent } from 'react'
import { useUploadDocument } from '../hooks/useUploadDocument'
import { ApiError, messageFor } from '../lib/apiError'
import { strings } from '../lib/strings.es'
import { Alert } from './Alert'
import { Button } from './Button'
import { Icon } from './icons'
import { buttonClasses, PANEL } from '../lib/styles'

interface DocumentUploadFormProps {
  userId: string
  subjectId: string
  /** The API answered 403 or 404: the subject is not available to this account any more. */
  onSubjectUnavailable: (status: 403 | 404) => void
}

const text = strings.materials.upload

function uploadMessage(error: Error): string {
  if (!(error instanceof ApiError)) {
    return strings.errors.unknown
  }
  if (error.kind === 'timeout') {
    return text.timeout
  }
  if (error.status === 422 && error.reason) {
    return text.reasons[error.reason]
  }
  return messageFor(error)
}

/** One file at a time. The API decides the type and the size; the form only needs a file. */
export function DocumentUploadForm({
  userId,
  subjectId,
  onSubjectUnavailable,
}: DocumentUploadFormProps) {
  const upload = useUploadDocument(userId, subjectId)
  const inputRef = useRef<HTMLInputElement>(null)
  const submitRef = useRef<HTMLButtonElement>(null)
  const [missingFile, setMissingFile] = useState(false)
  // A dropped file waits here for the submit; choosing with the file control replaces it.
  const [dropped, setDropped] = useState<File | null>(null)
  const [tooMany, setTooMany] = useState(false)
  // The name picked with the file control, shown beside the Spanish button that stands for it.
  const [picked, setPicked] = useState<string | null>(null)
  const [dragging, setDragging] = useState(false)
  const areaRef = useRef<HTMLDivElement>(null)

  // A file released beside the area would be opened by the browser in place of the application,
  // and the session lives in memory: while this form is shown, such a drop does nothing.
  useEffect(() => {
    const block = (event: globalThis.DragEvent) => {
      const transfer = event.dataTransfer
      if (!transfer || !Array.from(transfer.types).includes('Files')) return
      event.preventDefault()
      if (!areaRef.current?.contains(event.target as Node)) transfer.dropEffect = 'none'
    }
    window.addEventListener('dragover', block)
    window.addEventListener('drop', block)
    return () => {
      window.removeEventListener('dragover', block)
      window.removeEventListener('drop', block)
    }
  }, [])
  const inputId = useId()
  const noticeId = `${inputId}-notice`
  const errorId = `${inputId}-error`

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (upload.isPending) {
      return
    }
    const file = dropped ?? inputRef.current?.files?.[0]
    if (!file) {
      setMissingFile(true)
      inputRef.current?.focus()
      return
    }
    setMissingFile(false)
    upload.mutate(file, {
      onSettled: () => submitRef.current?.focus(),
      onSuccess: () => {
        setDropped(null)
        setPicked(null)
        if (inputRef.current) {
          inputRef.current.value = ''
        }
      },
      onError: (failure) => {
        if (failure instanceof ApiError && (failure.status === 403 || failure.status === 404)) {
          onSubjectUnavailable(failure.status)
        }
      },
    })
  }

  function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault()
    setDragging(false)
    if (upload.isPending) {
      return
    }
    const files = Array.from(event.dataTransfer.files)
    if (files.length === 0) {
      return
    }
    if (inputRef.current) {
      inputRef.current.value = ''
    }
    setMissingFile(false)
    setTooMany(files.length > 1)
    setPicked(null)
    setDropped(files.length === 1 ? (files[0] ?? null) : null)
  }

  const error = upload.error
  // 401 ends the session; 403 and 404 replace the whole page, so no message is needed for them.
  const showError =
    error !== null && !(error instanceof ApiError && [401, 403, 404].includes(error.status ?? 0))

  return (
    <section aria-labelledby={`${inputId}-heading`} className={`${PANEL} flex flex-col gap-3`}>
      <h2 id={`${inputId}-heading`} className="text-lg font-semibold">
        {text.heading}
      </h2>
      <p id={noticeId} className="text-sm text-ink">
        {text.notice}
      </p>
      {showError ? <Alert variant="error">{uploadMessage(error)}</Alert> : null}
      <form onSubmit={onSubmit} noValidate className="flex flex-col gap-3">
        {/* Dropping is an extra way to choose: the file control stays the keyboard way. */}
        <div
          ref={areaRef}
          data-drop-area
          onDragOver={(event) => {
            event.preventDefault()
            setDragging(!upload.isPending)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          className={`flex flex-col gap-2 rounded-card border-2 border-dashed px-4 py-3 ${dragging ? 'border-accent bg-accent-soft' : 'border-control-line bg-canvas'}`}
        >
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
            <span aria-hidden="true" className="text-accent [&>svg]:h-7 [&>svg]:w-7">
              <Icon name="upload" />
            </span>
            <label
              id={`${inputId}-label`}
              htmlFor={inputId}
              className="text-sm font-medium text-ink"
            >
              {text.fileLabel}
            </label>
            {/* The native control, transparent over a button with Spanish text. */}
            <span className="relative inline-flex">
              <input
                id={inputId}
                ref={inputRef}
                type="file"
                // The visible text of the button is part of the name.
                aria-labelledby={`${inputId}-label ${inputId}-choose`}
                accept=".pdf,.txt,.md"
                disabled={upload.isPending}
                aria-describedby={[noticeId, missingFile ? errorId : null]
                  .filter(Boolean)
                  .join(' ')}
                aria-invalid={missingFile ? true : undefined}
                onChange={(event) => {
                  setPicked(event.target.files?.[0]?.name ?? null)
                  setDropped(null)
                  setTooMany(false)
                  setMissingFile(false)
                }}
                className="peer absolute inset-0 z-10 w-full cursor-pointer opacity-0 disabled:cursor-not-allowed"
              />
              <span
                id={`${inputId}-choose`}
                className={`${buttonClasses('secondary')} peer-focus-visible:ring-2 peer-focus-visible:ring-accent peer-disabled:opacity-60`}
              >
                {text.choose}
              </span>
            </span>
            <p className="text-sm text-ink-muted">{text.dropHint}</p>
          </div>
          {/* Always present, so that the selection is announced when it appears. */}
          <p role="status" className="break-words text-sm font-medium empty:sr-only">
            {dropped || picked ? <bdi>{text.selected(dropped?.name ?? picked ?? '')}</bdi> : null}
          </p>
          {tooMany ? (
            <p role="alert" className="text-sm text-danger">
              {text.oneAtATime}
            </p>
          ) : null}
          {missingFile ? (
            <p id={errorId} role="alert" className="text-xs text-danger">
              {text.noFile}
            </p>
          ) : null}
        </div>
        <div className="self-start">
          <Button ref={submitRef} type="submit" pending={upload.isPending}>
            {upload.isPending ? text.submitting : text.submit}
          </Button>
        </div>
      </form>
    </section>
  )
}
