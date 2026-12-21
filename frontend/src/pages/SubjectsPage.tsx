import { Icon } from '../components/icons'
import { Link } from 'react-router-dom'
import { Card } from '../components/Card'
import { CreateSubjectForm } from '../components/CreateSubjectForm'
import { EmptyState } from '../components/EmptyState'
import { ErrorState } from '../components/ErrorState'
import { HistorySection } from '../components/HistorySection'
import { LoadingState } from '../components/LoadingState'
import { PageHeader } from '../components/PageHeader'
import { useSession } from '../hooks/useSession'
import { useSubjects } from '../hooks/useSubjects'
import { ApiError, messageFor } from '../lib/apiError'
import {
  learningProgressEnabled,
  practiceHistoryEnabled,
  studentPracticeEnabled,
} from '../lib/features'
import { strings } from '../lib/strings.es'
import { buttonClasses, CARD_GRID, STANDALONE_LINK } from '../lib/styles'

/**
 * The subjects the API returns to the signed-in user. A teacher also gets the create form and a
 * link to the page of each subject; a student gets a link to the chat of each subject and the
 * action to delete the whole history.
 */
export default function SubjectsPage() {
  const { user } = useSession()
  const userId = user?.id ?? ''
  const isTeacher = user?.role === 'teacher'
  const subjects = useSubjects(userId)

  const error = subjects.error instanceof ApiError ? subjects.error : null
  // A 401 ends the session and the router leaves this page: never flash an error for it.
  const sessionEnding = error?.status === 401

  let content
  if (subjects.isPending || sessionEnding) {
    content = <LoadingState label={strings.subjects.loading} />
  } else if (subjects.isError) {
    content = (
      <ErrorState
        message={error ? messageFor(error) : strings.errors.unknown}
        onRetry={() => void subjects.refetch()}
      />
    )
  } else if (subjects.data.length === 0) {
    content = (
      <EmptyState
        message={isTeacher ? strings.subjects.emptyTeacher : strings.subjects.emptyStudent}
      />
    )
  } else {
    content = (
      <ul aria-label={strings.subjects.listLabel} className={CARD_GRID}>
        {subjects.data.map((subject) => (
          <Card
            as="li"
            key={subject.id}
            className="flex min-w-0 flex-col gap-2 [overflow-wrap:anywhere]"
          >
            <h2 className="max-w-full break-words text-lg font-semibold">
              {isTeacher ? (
                <Link className={`${STANDALONE_LINK} text-lg!`} to={`/subjects/${subject.id}`}>
                  {subject.name}
                </Link>
              ) : (
                subject.name
              )}
            </h2>
            {subject.description ? (
              <p className="max-w-full whitespace-pre-line break-words text-sm text-ink-muted">
                {subject.description}
              </p>
            ) : null}
            {isTeacher ? null : (
              <div className="mt-auto flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-line pt-3">
                <Link
                  className={`${buttonClasses('secondary')} max-w-full gap-2 break-words [overflow-wrap:anywhere]!`}
                  to={`/subjects/${subject.id}/chat`}
                  aria-label={strings.chat.openChat(subject.name)}
                >
                  <Icon name="chat" />
                  {strings.chat.openChatShort}
                </Link>
                {studentPracticeEnabled() ? (
                  <Link
                    className={STANDALONE_LINK}
                    to={`/subjects/${subject.id}/practice`}
                    aria-label={strings.studentPractice.link(subject.name)}
                  >
                    {strings.studentPractice.linkShort}
                  </Link>
                ) : null}
                {practiceHistoryEnabled() ? (
                  <Link
                    className={STANDALONE_LINK}
                    to={`/subjects/${subject.id}/practice-history`}
                    aria-label={strings.practiceHistory.link(subject.name)}
                  >
                    {strings.practiceHistory.crumb}
                  </Link>
                ) : null}
              </div>
            )}
          </Card>
        ))}
      </ul>
    )
  }

  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title={isTeacher ? strings.subjects.titleTeacher : strings.subjects.titleStudent}
      />
      {isTeacher ? (
        <div className="grid grid-cols-1 items-start gap-4 xl:grid-cols-[22rem_minmax(0,1fr)]">
          <CreateSubjectForm userId={userId} />
          <div className="min-w-0">{content}</div>
        </div>
      ) : (
        <>
          {learningProgressEnabled() ? (
            <p>
              <Link className={STANDALONE_LINK} to="/practice-overview">
                {strings.learningProgress.link}
              </Link>
            </p>
          ) : null}
          {content}
        </>
      )}
      {isTeacher ? null : <HistorySection userId={userId} />}
    </div>
  )
}
