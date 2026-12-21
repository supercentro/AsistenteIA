import { Link } from 'react-router-dom'
import { useFocusOnMount } from '../hooks/useFocusOnMount'
import { ApiError, messageFor } from '../lib/apiError'
import { useSubjectUnavailable } from '../hooks/useSubjectUnavailable'
import { strings } from '../lib/strings.es'
import ForbiddenPage from '../pages/ForbiddenPage'
import { ErrorState } from './ErrorState'
import { LoadingState } from './LoadingState'
import { STANDALONE_LINK } from '../lib/styles'

const text = strings.studentPractice

function Unavailable({ body }: { body: string }) {
  useSubjectUnavailable()
  const heading = useFocusOnMount<HTMLHeadingElement>()
  return (
    <section className="flex flex-col items-start gap-3">
      <h1 ref={heading} tabIndex={-1} className="text-2xl font-semibold">
        {text.unavailable.title}
      </h1>
      <p className="text-ink-muted">{body}</p>
      <Link className={STANDALONE_LINK} to="/subjects">
        {text.backToSubjects}
      </Link>
    </section>
  )
}

interface UnreadProps {
  error: Error | null
  /** What a 404 means on this screen. */
  missing: string
  retry: () => void
}

/** What a read of the practice that did not bring data shows. */
export function PracticeUnread({ error, missing, retry }: UnreadProps) {
  const failure = error instanceof ApiError ? error : null
  // A 401 ends the session and a missing consent re-opens its screen: the router leaves the page.
  if (!error || failure?.status === 401 || failure?.code === 'CONSENT_REQUIRED') {
    return <LoadingState label={text.loading} />
  }
  if (failure?.status === 403) return <ForbiddenPage />
  if (failure?.status === 404) return <Unavailable body={missing} />
  return (
    <ErrorState message={failure ? messageFor(failure) : strings.errors.unknown} onRetry={retry} />
  )
}
