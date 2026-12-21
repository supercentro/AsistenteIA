import { Link } from 'react-router-dom'
import { ApiError, messageFor } from '../lib/apiError'
import {
  practiceHistoryEnabled,
  practiceQuestionsEnabled,
  teacherTopicsEnabled,
} from '../lib/features'
import { strings } from '../lib/strings.es'
import type { Document } from '../types/api'
import { Alert } from './Alert'
import { ConfirmPanel } from './ConfirmPanel'
import { Icon } from './icons'
import { STANDALONE_LINK } from '../lib/styles'

interface DocumentRowProps {
  document: Document
  /** A deletion of this very document is in flight. */
  deleting: boolean
  /** Some deletion is in flight: no other confirm control may be used meanwhile. */
  deletionBusy: boolean
  deleteError: Error | null
  onDelete: (documentId: string) => void
}

const text = strings.materials

const STATUS_TONES: Record<Document['status'], string> = {
  pending: 'border-line bg-head text-ink',
  processing: 'border-info-line bg-info-soft text-info-ink',
  ready: 'border-success-line bg-success-soft text-success-ink',
  failed: 'border-danger-line bg-danger-soft text-danger-ink',
}

function failureSentence(code: string | null | undefined): string {
  const known = text.failures as Record<string, string>
  return (code && known[code]) || text.failures.generic
}

/** One document: name, type, size, chunks, status in words, and the inline deletion confirmation. */
export function DocumentRow({
  document: item,
  deleting,
  deletionBusy,
  deleteError,
  onDelete,
}: DocumentRowProps) {
  return (
    <li className="grid min-w-0 grid-cols-1 gap-x-4 gap-y-1 border-b border-line px-4 py-2 last:border-b-0 @3xl:grid-cols-[var(--document-columns)] @3xl:items-center">
      <p className="flex min-w-0 items-center gap-2 font-medium break-words">
        <span aria-hidden="true" className="text-accent">
          <Icon name="file" />
        </span>
        <bdi className="min-w-0 [overflow-wrap:anywhere]">{item.filename}</bdi>
      </p>
      <p className="flex flex-wrap gap-x-3 text-sm text-ink-muted @3xl:contents">
        <span>{text.documents.types[item.content_type] ?? text.documents.otherType}</span>
        <span>{text.documents.size(item.size_bytes)}</span>
        <span>{text.documents.chunks(item.chunks_count)}</span>
      </p>
      <p>
        <span
          className={`inline-block rounded-full border px-2.5 py-0.5 text-xs font-semibold ${STATUS_TONES[item.status]}`}
        >
          {text.status[item.status]}
        </span>
      </p>
      <div className="flex min-w-0 flex-wrap items-center gap-x-4 has-[[role=group]]:basis-full @3xl:justify-end @3xl:has-[[role=group]]:col-span-full [&>div:has(>[role=group])]:w-full">
        {teacherTopicsEnabled() &&
        item.status === 'ready' &&
        item.content_type === 'application/pdf' ? (
          <Link
            className={STANDALONE_LINK}
            aria-label={strings.topics.documentLink(item.filename)}
            to={`/subjects/${item.subject_id}/documents/${item.id}/topics`}
          >
            {strings.topics.shortLink}
          </Link>
        ) : null}
        {practiceQuestionsEnabled() && item.status === 'ready' ? (
          <Link
            className={STANDALONE_LINK}
            aria-label={strings.practice.documentLink(item.filename)}
            to={`/subjects/${item.subject_id}/documents/${item.id}/practice`}
          >
            {strings.practice.shortLink}
          </Link>
        ) : null}
        <ConfirmPanel
          id={item.id}
          triggerLabel={text.remove.action(item.filename)}
          triggerText={text.remove.short}
          question={text.remove.confirmQuestion(item.filename)}
          body={
            practiceHistoryEnabled() ? text.remove.confirmBodyWithPractice : text.remove.confirmBody
          }
          confirmLabel={text.remove.confirm}
          workingLabel={text.remove.working}
          cancelLabel={text.remove.cancel}
          pending={deleting}
          busy={deletionBusy}
          onConfirm={() => onDelete(item.id)}
        />
      </div>
      {item.status === 'failed' ? (
        <p className="col-span-full text-sm break-words text-danger-ink">
          {failureSentence(item.error_code)}
        </p>
      ) : null}
      {deleteError ? (
        <div className="col-span-full">
          <Alert variant="error">
            {deleteError instanceof ApiError ? messageFor(deleteError) : strings.errors.unknown}
          </Alert>
        </div>
      ) : null}
    </li>
  )
}
