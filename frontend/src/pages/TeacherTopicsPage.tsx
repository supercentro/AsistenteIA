import { Breadcrumbs } from '../components/Breadcrumbs'
import { PageHeader } from '../components/PageHeader'
import { Link, useParams } from 'react-router-dom'
import { ErrorState } from '../components/ErrorState'
import { InsufficientData } from '../components/InsufficientData'
import { LoadingState } from '../components/LoadingState'
import { TopicRanking } from '../components/TopicRanking'
import { SubjectNotFound } from '../components/SubjectNotFound'
import { useFocusOnMount } from '../hooks/useFocusOnMount'
import { useSession } from '../hooks/useSession'
import { useTopicRanking } from '../hooks/useTopics'
import { formatDay } from '../lib/activityFormat'
import { ApiError, messageFor } from '../lib/apiError'
import { strings } from '../lib/strings.es'
import type { TopicRankingResponse } from '../types/api'
import ForbiddenPage from './ForbiddenPage'
import { PANEL, STANDALONE_LINK } from '../lib/styles'

const text = strings.topics.ranking

export default function TeacherTopicsPage() {
  const { subjectId = '' } = useParams()
  return <Content key={subjectId} subjectId={subjectId} />
}

function Content({ subjectId }: { subjectId: string }) {
  const { user } = useSession()
  const query = useTopicRanking(user?.id ?? '', subjectId)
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

function Figures({ data }: { data: TopicRankingResponse }) {
  if (data.topics_defined === 0) {
    return <p className="rounded-card border border-line bg-surface p-4">{text.noTopics}</p>
  }
  if (data.window.weeks === 0) {
    return (
      <p role="status" className="rounded-card border border-line bg-surface p-4">
        {strings.activity.noWeeks}
      </p>
    )
  }
  if (data.topics.length === 0) {
    return (
      <div role="status" className="rounded-card border border-line bg-surface p-4">
        <p className="font-medium">
          <InsufficientData />
        </p>
        <p className="text-sm text-ink-muted">{text.nothingToShow}</p>
      </div>
    )
  }
  return (
    <div className={PANEL}>
      <TopicRanking topics={data.topics} />
    </div>
  )
}

function Loaded({ subjectId, data }: { subjectId: string; data: TopicRankingResponse }) {
  const heading = useFocusOnMount<HTMLHeadingElement>()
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
                to: `/subjects/${subjectId}/activity`,
                label: strings.nav.activity,
                name: text.back,
              },
            ]}
          />
        }
      >
        {data.window.weeks > 0 ? (
          <p className="text-sm text-ink-muted">
            {strings.activity.window(formatDay(data.window.start), formatDay(data.window.end))}
          </p>
        ) : null}
      </PageHeader>
      <Figures data={data} />
      {data.restarted_documents.length > 0 ? (
        <section aria-labelledby="topics-restarted" className={`${PANEL} flex flex-col gap-2`}>
          <h2 id="topics-restarted" className="text-lg font-semibold">
            {text.restartedHeading}
          </h2>
          <ul className="flex flex-col gap-1 text-sm [overflow-wrap:anywhere]">
            {data.restarted_documents.map((item) => (
              <li key={item.document_id}>
                {text.restartedItem(item.filename, formatDay(item.counting_from))}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      {data.documents_without_topics.length > 0 ? (
        <section aria-labelledby="topics-without" className={`${PANEL} flex flex-col gap-2`}>
          <h2 id="topics-without" className="text-lg font-semibold">
            {text.withoutHeading}
          </h2>
          <ul className="flex flex-col gap-2 text-sm [overflow-wrap:anywhere]">
            {data.documents_without_topics.map((item) => (
              <li key={item.document_id} className="flex flex-col">
                <bdi className="font-medium">{item.filename}</bdi>
                <span className="text-ink-muted">{text.reasons[item.reason]}</span>
                {item.reason === 'not_defined' ? (
                  <Link
                    className={STANDALONE_LINK}
                    to={`/subjects/${subjectId}/documents/${item.document_id}/topics`}
                  >
                    {text.define(item.filename)}
                  </Link>
                ) : null}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      <p className="max-w-[110ch] text-sm text-ink-muted">{text.note(data.minimum_group)}</p>
    </div>
  )
}
