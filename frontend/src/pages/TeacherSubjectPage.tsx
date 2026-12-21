import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { EnrollmentsSection } from '../components/EnrollmentsSection'
import { ErrorState } from '../components/ErrorState'
import { LoadingState } from '../components/LoadingState'
import { useEnrollments } from '../hooks/useEnrollments'
import { useSession } from '../hooks/useSession'
import { useSubject } from '../hooks/useSubject'
import { ApiError, messageFor } from '../lib/apiError'
import {
  teacherActivityEnabled,
  teacherRecommendationsEnabled,
  teacherSignalsEnabled,
} from '../lib/features'
import { SubjectNotFound } from '../components/SubjectNotFound'
import { strings } from '../lib/strings.es'
import ForbiddenPage from './ForbiddenPage'
import { STANDALONE_LINK } from '../lib/styles'

const text = strings.materials

function BackLink() {
  return (
    <Link className={STANDALONE_LINK} to="/subjects">
      {text.back}
    </Link>
  )
}

/** One page per subject: the key drops the state of the previous subject when the route changes. */
export default function TeacherSubjectPage() {
  const { subjectId = '' } = useParams()
  return <SubjectContent key={subjectId} subjectId={subjectId} />
}

/** A teacher's page for one subject: its links and its enrolled students. */
function SubjectContent({ subjectId }: { subjectId: string }) {
  const { user } = useSession()
  const userId = user?.id ?? ''
  const subject = useSubject(userId, subjectId)
  const enrollments = useEnrollments(userId, subjectId)
  const [unavailable, setUnavailable] = useState<403 | null>(null)

  const statuses = [subject.error, enrollments.error]
    .filter((error): error is ApiError => error instanceof ApiError)
    .map((error) => error.status)
  if (unavailable === 403 || statuses.includes(403)) {
    return <ForbiddenPage />
  }
  if (statuses.includes(404) || statuses.includes(422)) {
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
      <BackLink />
      <header className="flex flex-col gap-1">
        <h1 className="break-words text-2xl font-semibold">{subject.data.name}</h1>
        {subject.data.description ? (
          <p className="whitespace-pre-line break-words text-ink-muted">
            {subject.data.description}
          </p>
        ) : null}
        <div className="flex flex-wrap gap-x-6">
          <Link className={STANDALONE_LINK} to={`/subjects/${subjectId}/documents`}>
            {text.open}
          </Link>
          {teacherActivityEnabled() ? (
            <Link className={STANDALONE_LINK} to={`/subjects/${subjectId}/activity`}>
              {strings.activity.link}
            </Link>
          ) : null}
          {teacherSignalsEnabled() ? (
            <Link className={STANDALONE_LINK} to={`/subjects/${subjectId}/activity/signals`}>
              {strings.signals.link}
            </Link>
          ) : null}
          {teacherRecommendationsEnabled() ? (
            <Link
              className={STANDALONE_LINK}
              to={`/subjects/${subjectId}/activity/recommendations`}
            >
              {strings.recommendations.link}
            </Link>
          ) : null}
        </div>
      </header>
      <EnrollmentsSection
        userId={userId}
        subjectId={subjectId}
        enrollments={enrollments}
        onSubjectUnavailable={() => setUnavailable(403)}
      />
    </div>
  )
}
