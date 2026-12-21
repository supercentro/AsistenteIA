import { Icon } from '../components/icons'
import { Breadcrumbs } from '../components/Breadcrumbs'
import { PageHeader } from '../components/PageHeader'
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
import { CARD_GRID, PANEL, STANDALONE_LINK } from '../lib/styles'

const text = strings.materials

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

  const sections = [
    { on: true, to: 'documents', label: text.open, icon: <Icon name="file" /> },
    {
      on: teacherActivityEnabled(),
      to: 'activity',
      label: strings.activity.link,
      icon: <Icon name="pulse" />,
    },
    {
      on: teacherSignalsEnabled(),
      to: 'activity/signals',
      label: strings.signals.link,
      icon: <Icon name="info" />,
    },
    {
      on: teacherRecommendationsEnabled(),
      to: 'activity/recommendations',
      label: strings.recommendations.link,
      icon: <Icon name="layers" />,
    },
  ]
    .filter((section) => section.on)
    .map((section) => ({ ...section, to: `/subjects/${subjectId}/${section.to}` }))

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title={subject.data.name} crumbs={<Breadcrumbs subjectId={subjectId} />}>
        {subject.data.description ? (
          <p className="max-w-[110ch] whitespace-pre-line break-words text-ink-muted">
            {subject.data.description}
          </p>
        ) : null}
      </PageHeader>
      <div className={CARD_GRID}>
        {sections.map((section) => (
          <div key={section.to} className={`${PANEL} flex items-center gap-3 py-2`}>
            <span className="text-accent">{section.icon}</span>
            <Link className={STANDALONE_LINK} to={section.to}>
              {section.label}
            </Link>
          </div>
        ))}
      </div>
      <EnrollmentsSection
        userId={userId}
        subjectId={subjectId}
        enrollments={enrollments}
        onSubjectUnavailable={() => setUnavailable(403)}
      />
    </div>
  )
}
