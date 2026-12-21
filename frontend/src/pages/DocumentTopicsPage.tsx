import { Breadcrumbs } from '../components/Breadcrumbs'
import { PageHeader } from '../components/PageHeader'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Alert } from '../components/Alert'
import { Button } from '../components/Button'
import { ErrorState } from '../components/ErrorState'
import { LoadingState } from '../components/LoadingState'
import { TopicEditor } from '../components/TopicEditor'
import { SubjectNotFound } from '../components/SubjectNotFound'
import { useFocusOnMount } from '../hooks/useFocusOnMount'
import { useSession } from '../hooks/useSession'
import { useDocumentTopics, useSaveDocumentTopics } from '../hooks/useTopics'
import { formatDay } from '../lib/activityFormat'
import { ApiError, messageFor } from '../lib/apiError'
import { strings } from '../lib/strings.es'
import type { DocumentTopicsResponse } from '../types/api'
import ForbiddenPage from './ForbiddenPage'
import { STANDALONE_LINK } from '../lib/styles'

const text = strings.topics.editor

export default function DocumentTopicsPage() {
  const { subjectId = '', documentId = '' } = useParams()
  return <Content key={documentId} subjectId={subjectId} documentId={documentId} />
}

interface Ids {
  subjectId: string
  documentId: string
}

function Content({ subjectId, documentId }: Ids) {
  const { user } = useSession()
  const query = useDocumentTopics(user?.id ?? '', subjectId, documentId)
  const error = query.error instanceof ApiError ? query.error : null

  if (error?.status === 403) return <ForbiddenPage />
  if (error?.status === 404) return <SubjectNotFound />
  if (query.isPending || error?.status === 401) return <LoadingState label={text.loading} />
  if (query.data === undefined) {
    return (
      <ErrorState
        message={error ? messageFor(error) : strings.errors.unknown}
        onRetry={() => void query.refetch()}
      />
    )
  }
  return (
    <Loaded
      subjectId={subjectId}
      documentId={documentId}
      data={query.data}
      reload={async () => {
        const result = await query.refetch()
        const failure = failureText(result.error)
        return failure === null && result.data ? { data: result.data } : { failure }
      }}
    />
  )
}

function failureText(error: Error | null): string | null {
  if (!(error instanceof ApiError)) return error ? strings.errors.unknown : null
  if (error.topicReason === 'stale') return text.errors.stale
  if (error.topicReason === 'overlap') return text.errors.overlap
  if (error.status === 422) return text.errors.invalid
  return messageFor(error)
}

interface LoadedProps extends Ids {
  data: DocumentTopicsResponse
  /** Reads the topics again: the stored set, or the text of the failure. */
  reload: () => Promise<{ data: DocumentTopicsResponse } | { failure: string | null }>
}

function Loaded({ subjectId, documentId, data, reload }: LoadedProps) {
  const { user } = useSession()
  const heading = useFocusOnMount<HTMLHeadingElement>()
  const save = useSaveDocumentTopics(user?.id ?? '', subjectId, documentId)
  // The set the rows are built from. Only a save or a reload of this visit replaces it, with the
  // answer itself: the cache is told later, and a save left behind by an earlier visit also writes
  // to it, which must not erase what is being typed. A save from an old set is refused as stale.
  const [shown, setShown] = useState(data)
  const [generation, setGeneration] = useState(0)
  const [reloadFailure, setReloadFailure] = useState<string | null>(null)
  const stale = save.error instanceof ApiError && save.error.topicReason === 'stale'

  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title={text.title}
        headingRef={heading}
        crumbs={
          <Breadcrumbs
            subjectId={subjectId}
            current={strings.nav.topics}
            via={[
              {
                to: `/subjects/${subjectId}/documents`,
                label: strings.nav.materials,
                name: strings.materials.backToList,
              },
            ]}
          />
        }
        actions={
          <Link className={STANDALONE_LINK} to={`/subjects/${subjectId}/activity/topics`}>
            {strings.topics.link}
          </Link>
        }
      >
        <p className="break-words text-ink-muted">
          <bdi>{data.filename}</bdi>
        </p>
      </PageHeader>
      {data.source === 'bookmarks' ? (
        <p className="text-sm text-ink-muted">{text.fromBookmarks}</p>
      ) : null}
      {data.counting_from ? (
        <p className="text-sm text-ink-muted">{text.countingFrom(formatDay(data.counting_from))}</p>
      ) : null}
      <p role="status" className="text-sm font-medium text-ink">
        {save.isSuccess ? text.saved : ''}
      </p>
      {shown.editable && shown.last_page !== null ? (
        <TopicEditor
          key={generation}
          saved={shown.topics}
          lastPage={shown.last_page}
          savedBefore={shown.revision > 0}
          saving={save.isPending}
          failure={failureText(save.error)}
          onSave={(topics) => {
            setReloadFailure(null)
            save.mutate(
              { revision: shown.revision, topics },
              {
                // The rows are rebuilt, so the focus goes to the heading above the message.
                onSuccess: (stored) => {
                  setShown(stored)
                  setGeneration((value) => value + 1)
                  heading.current?.focus()
                },
              },
            )
          }}
        />
      ) : (
        <p className="rounded-card border border-line bg-surface p-4">
          {text.unavailable[shown.reason ?? 'not_ready']}
        </p>
      )}
      {reloadFailure ? <Alert variant="error">{reloadFailure}</Alert> : null}
      {stale ? (
        <div>
          <Button
            variant="secondary"
            onClick={() => {
              setReloadFailure(null)
              void reload().then((result) => {
                // A failed reload changes nothing: the typed rows are all there is of them.
                if (!('data' in result)) {
                  setReloadFailure(result.failure)
                  return
                }
                setShown(result.data)
                save.reset()
                setGeneration((value) => value + 1)
                // The reload button goes away with the refusal, so the focus needs a place.
                heading.current?.focus()
              })
            }}
          >
            {text.reload}
          </Button>
        </div>
      ) : null}
    </div>
  )
}
