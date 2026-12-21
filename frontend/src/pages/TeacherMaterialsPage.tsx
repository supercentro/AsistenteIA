import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { DocumentUploadForm } from '../components/DocumentUploadForm'
import { DocumentsSection } from '../components/DocumentsSection'
import { ErrorState } from '../components/ErrorState'
import { LoadingState } from '../components/LoadingState'
import { PageHeader } from '../components/PageHeader'
import { SubjectNotFound } from '../components/SubjectNotFound'
import { useDocuments } from '../hooks/useDocuments'
import { useSession } from '../hooks/useSession'
import { useSubject } from '../hooks/useSubject'
import { ApiError, messageFor } from '../lib/apiError'
import { strings } from '../lib/strings.es'
import ForbiddenPage from './ForbiddenPage'

const text = strings.materials

/** One page per subject: the key drops the state of the previous subject when the route changes. */
export default function TeacherMaterialsPage() {
  const { subjectId = '' } = useParams()
  return <MaterialsContent key={subjectId} subjectId={subjectId} />
}

/** The material of one subject: the upload area and the list of documents. */
function MaterialsContent({ subjectId }: { subjectId: string }) {
  const { user } = useSession()
  const userId = user?.id ?? ''
  const subject = useSubject(userId, subjectId)
  const documents = useDocuments(userId, subjectId)
  const [unavailable, setUnavailable] = useState<403 | 404 | null>(null)

  const statuses = [subject.error, documents.error]
    .filter((error): error is ApiError => error instanceof ApiError)
    .map((error) => error.status)
  if (unavailable === 403 || statuses.includes(403)) {
    return <ForbiddenPage />
  }
  if (unavailable === 404 || statuses.includes(404) || statuses.includes(422)) {
    return <SubjectNotFound />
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

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title={text.title}
        back={{ to: `/subjects/${subjectId}`, label: text.backToSubject }}
      >
        <p className="max-w-full break-words text-ink-muted">
          <bdi>{subject.data.name}</bdi>
        </p>
      </PageHeader>
      <DocumentUploadForm
        userId={userId}
        subjectId={subjectId}
        onSubjectUnavailable={setUnavailable}
      />
      <DocumentsSection userId={userId} subjectId={subjectId} documents={documents} />
    </div>
  )
}
