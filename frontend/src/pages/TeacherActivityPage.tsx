import { Link, useParams } from 'react-router-dom'
import { Breadcrumbs } from '../components/Breadcrumbs'
import { PageHeader } from '../components/PageHeader'
import { ActivityDashboard } from '../components/ActivityDashboard'
import { useFocusOnMount } from '../hooks/useFocusOnMount'
import { ErrorState } from '../components/ErrorState'
import { LoadingState } from '../components/LoadingState'
import { useActivity } from '../hooks/useActivity'
import { useSession } from '../hooks/useSession'
import { ApiError, messageFor } from '../lib/apiError'
import { teacherTopicsEnabled } from '../lib/features'
import { SubjectNotFound } from '../components/SubjectNotFound'
import { strings } from '../lib/strings.es'
import type { ActivityResponse } from '../types/api'
import ForbiddenPage from './ForbiddenPage'
import { STANDALONE_LINK } from '../lib/styles'

const text = strings.activity

/** One page per subject: the key drops the state of the previous subject when the route changes. */
export default function TeacherActivityPage() {
  const { subjectId = '' } = useParams()
  return <ActivityContent key={subjectId} subjectId={subjectId} />
}

function ActivityContent({ subjectId }: { subjectId: string }) {
  const { user } = useSession()
  const query = useActivity(user?.id ?? '', subjectId)
  const error = query.error instanceof ApiError ? query.error : null

  if (error?.status === 403) return <ForbiddenPage />
  if (error?.status === 404 || error?.status === 422) return <SubjectNotFound />
  if (query.isPending || error?.status === 401) return <LoadingState label={text.loading} />
  if (query.data === undefined) {
    return (
      <ErrorState
        message={error ? messageFor(error) : strings.errors.unknown}
        onRetry={() => void query.refetch()}
      />
    )
  }
  return <ActivityView subjectId={subjectId} data={query.data} />
}

/** The loaded page: its heading takes the focus once, so a keyboard user lands on the new screen. */
function ActivityView({ subjectId, data }: { subjectId: string; data: ActivityResponse }) {
  const heading = useFocusOnMount<HTMLHeadingElement>()
  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title={text.title}
        headingRef={heading}
        crumbs={<Breadcrumbs subjectId={subjectId} current={strings.nav.activity} />}
        actions={
          teacherTopicsEnabled() ? (
            <Link className={STANDALONE_LINK} to={`/subjects/${subjectId}/activity/topics`}>
              {strings.topics.link}
            </Link>
          ) : null
        }
      />
      <ActivityDashboard data={data} />
    </div>
  )
}
