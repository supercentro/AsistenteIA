import { Breadcrumbs } from '../components/Breadcrumbs'
import { PageHeader } from '../components/PageHeader'
import { Link, useParams } from 'react-router-dom'
import { ErrorState } from '../components/ErrorState'
import { LoadingState } from '../components/LoadingState'
import { SignalsTable } from '../components/SignalsTable'
import { SubjectNotFound } from '../components/SubjectNotFound'
import { useFocusOnMount } from '../hooks/useFocusOnMount'
import { useLearningSignals } from '../hooks/useLearningSignals'
import { useSession } from '../hooks/useSession'
import { formatDay } from '../lib/activityFormat'
import { ApiError, messageFor } from '../lib/apiError'
import { strings } from '../lib/strings.es'
import type { LearningSignalsResponse } from '../types/api'
import ForbiddenPage from './ForbiddenPage'
import { PANEL, STANDALONE_LINK } from '../lib/styles'

const text = strings.signals
const material = strings.topics.ranking
const BOX = PANEL

export default function TeacherSignalsPage() {
  const { subjectId = '' } = useParams()
  return <Content key={subjectId} subjectId={subjectId} />
}

function Content({ subjectId }: { subjectId: string }) {
  const { user } = useSession()
  const query = useLearningSignals(user?.id ?? '', subjectId)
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
  return <Loaded subjectId={subjectId} data={query.data} />
}

function Figures({ data }: { data: LearningSignalsResponse }) {
  if (data.topics_defined === 0) return <p className={BOX}>{material.noTopics}</p>
  if (data.window.weeks === 0) {
    return (
      <p role="status" className={BOX}>
        {strings.activity.noWeeks}
      </p>
    )
  }
  if (data.topics.length === 0) {
    return (
      <div role="status" className={BOX}>
        <p className="font-medium">{text.notEnough}</p>
        <p className="text-sm text-ink-muted">{text.notEnoughNote}</p>
      </div>
    )
  }
  return (
    <div className={PANEL}>
      <SignalsTable topics={data.topics} />
    </div>
  )
}

/** What the view must say with or without rows: how a student is counted and what is left out. */
function HowToRead({ minimumGroup }: { minimumGroup: number }) {
  return (
    <section aria-labelledby="signals-how" className={`${PANEL} flex flex-col gap-2 text-sm`}>
      <h2 id="signals-how" className="text-lg font-semibold">
        {text.noteHeading}
      </h2>
      <p className="font-medium">{text.check}</p>
      <p>{text.explanations}</p>
      <ul className="flex list-disc flex-col gap-1 pl-5">
        {text.limits(minimumGroup).map((limit) => (
          <li key={limit}>{limit}</li>
        ))}
      </ul>
      <p>{text.anonymity}</p>
    </section>
  )
}

function Loaded({ subjectId, data }: { subjectId: string; data: LearningSignalsResponse }) {
  const heading = useFocusOnMount<HTMLHeadingElement>()
  return (
    <div className="flex flex-col gap-4">
      <PageHeader
        title={text.title}
        headingRef={heading}
        crumbs={<Breadcrumbs subjectId={subjectId} current={strings.nav.signals} />}
      />
      <p className={BOX}>{text.experimental}</p>
      <div className="flex flex-col gap-2 text-sm text-ink-muted">
        {data.window.weeks > 0 ? (
          <p>{strings.activity.window(formatDay(data.window.start), formatDay(data.window.end))}</p>
        ) : null}
        <p>{text.rule}</p>
        <p>{text.linking(data.inheritance_gap_minutes)}</p>
      </div>
      <div className="grid grid-cols-1 items-start gap-4 xl:grid-cols-[minmax(0,2fr)_minmax(20rem,1fr)]">
        <div className="min-w-0">
          <Figures data={data} />
        </div>
        <HowToRead minimumGroup={data.minimum_group} />
      </div>
      {data.restarted_documents.length > 0 ? (
        <section aria-labelledby="signals-restarted" className="flex flex-col gap-2">
          <h2 id="signals-restarted" className="text-lg font-semibold">
            {material.restartedHeading}
          </h2>
          <ul className="flex flex-col gap-1 text-sm [overflow-wrap:anywhere]">
            {data.restarted_documents.map((item) => (
              <li key={item.document_id}>
                {material.restartedItem(item.filename, formatDay(item.counting_from))}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      {data.documents_without_topics.length > 0 ? (
        <section aria-labelledby="signals-without" className="flex flex-col gap-2">
          <h2 id="signals-without" className="text-lg font-semibold">
            {material.withoutHeading}
          </h2>
          <ul className="flex flex-col gap-2 text-sm [overflow-wrap:anywhere]">
            {data.documents_without_topics.map((item) => (
              <li key={item.document_id} className="flex flex-col">
                <bdi className="font-medium">{item.filename}</bdi>
                <span className="text-ink-muted">{material.reasons[item.reason]}</span>
                {item.reason === 'not_defined' ? (
                  <Link
                    className={STANDALONE_LINK}
                    to={`/subjects/${subjectId}/documents/${item.document_id}/topics`}
                  >
                    {material.define(item.filename)}
                  </Link>
                ) : null}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  )
}
