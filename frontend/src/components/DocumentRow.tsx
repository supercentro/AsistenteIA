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
    <li className="flex flex-col gap-2 rounded-card border border-line bg-surface p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <p className="min-w-0 break-words font-medium">
          <bdi>{item.filename}</bdi>
        </p>
        <p className="text-sm font-semibold">{text.status[item.status]}</p>
      </div>
      <p className="flex flex-wrap gap-x-3 text-sm text-ink-muted">
        <span>{text.documents.types[item.content_type] ?? text.documents.otherType}</span>
        <span>{text.documents.size(item.size_bytes)}</span>
        <span>{text.documents.chunks(item.chunks_count)}</span>
      </p>
      {item.status === 'failed' ? (
        <p className="break-words text-sm text-danger-ink">{failureSentence(item.error_code)}</p>
      ) : null}
      <div className="flex flex-wrap gap-x-6 empty:hidden">
        {teacherTopicsEnabled() &&
        item.status === 'ready' &&
        item.content_type === 'application/pdf' ? (
          <Link
            className={STANDALONE_LINK}
            to={`/subjects/${item.subject_id}/documents/${item.id}/topics`}
          >
            {strings.topics.documentLink(item.filename)}
          </Link>
        ) : null}
        {practiceQuestionsEnabled() && item.status === 'ready' ? (
          <Link
            className={STANDALONE_LINK}
            to={`/subjects/${item.subject_id}/documents/${item.id}/practice`}
          >
            {strings.practice.documentLink(item.filename)}
          </Link>
        ) : null}
      </div>
      {deleteError ? (
        <Alert variant="error">
          {deleteError instanceof ApiError ? messageFor(deleteError) : strings.errors.unknown}
        </Alert>
      ) : null}
      <ConfirmPanel
        id={item.id}
        triggerLabel={text.remove.action(item.filename)}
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
    </li>
  )
}
