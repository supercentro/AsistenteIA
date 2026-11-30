import type { ReactNode } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ErrorState } from '../components/ErrorState'
import { LeftOutDocuments } from '../components/LeftOutDocuments'
import { LoadingState } from '../components/LoadingState'
import { SuggestionList } from '../components/SuggestionList'
import { TopicsNotAvailable } from '../components/TopicsNotAvailable'
import { useFocusOnMount } from '../hooks/useFocusOnMount'
import { useRecommendationSources } from '../hooks/useRecommendationSources'
import { useSession } from '../hooks/useSession'
import { formatDay } from '../lib/activityFormat'
import { ApiError, messageFor } from '../lib/apiError'
import { composeRecommendations, type Recommendations } from '../lib/recommendations'
import { strings } from '../lib/strings.es'
import type { TopicRankingResponse } from '../types/api'
import ForbiddenPage from './ForbiddenPage'

const text = strings.recommendations
const material = strings.topics.ranking
const BOX = 'rounded-md border border-slate-300 bg-white p-4'

export default function TeacherRecommendationsPage() {
  const { subjectId = '' } = useParams()
  return <Content key={subjectId} subjectId={subjectId} />
}

function Content({ subjectId }: { subjectId: string }) {
  const { user } = useSession()
  const { ranking, signals, isReading, readAgain } = useRecommendationSources(
    user?.id ?? '',
    subjectId,
  )
  const errors = [ranking.error, signals.error].filter((e) => e instanceof ApiError)
  const has = (...status: (number | null)[]) => errors.some((e) => status.includes(e.status))

  // Either source can refuse or not exist: then nothing of the other one is shown.
  if (has(403)) return <ForbiddenPage />
  if (has(404, 422)) return <TopicsNotAvailable />
  if (isReading || has(401)) return <LoadingState label={text.loading} />
  if (ranking.isError || signals.isError || !ranking.data || !signals.data) {
    return (
      <ErrorState
        message={errors[0] ? messageFor(errors[0]) : strings.errors.unknown}
        onRetry={readAgain}
      />
    )
  }
  const composed = composeRecommendations(ranking.data, signals.data)
  if (composed === null) return <ErrorState message={text.changed} onRetry={readAgain} />
  return (
    <Loaded
      subjectId={subjectId}
      data={ranking.data}
      composed={composed}
      minimum={signals.data.minimum_group}
    />
  )
}

function Section({ id, title, children }: { id: string; title: string; children: ReactNode }) {
  return (
    <section aria-labelledby={id} className="flex flex-col gap-3">
      <h2 id={id} className="text-lg font-semibold">
        {title}
      </h2>
      {children}
    </section>
  )
}

function Suggestions({ subjectId, composed }: { subjectId: string; composed: Recommendations }) {
  return (
    <>
      <Section id="deepen" title={text.deepenHeading}>
        <p className="text-sm text-slate-600">{text.interest}</p>
        {composed.deepen.length > 0 ? (
          <SuggestionList items={composed.deepen} />
        ) : (
          <p className={BOX}>{material.nothingToShow}</p>
        )}
      </Section>
      <Section id="reinforce" title={text.reinforceHeading}>
        <p className="text-sm text-slate-600">{text.counted}</p>
        <Link
          className="text-sm text-slate-900 underline"
          to={`/subjects/${subjectId}/activity/signals`}
        >
          {strings.signals.link}
        </Link>
        {composed.reinforce.length > 0 ? (
          <SuggestionList items={composed.reinforce} />
        ) : (
          <p className={BOX}>{text.noReinforce}</p>
        )}
      </Section>
    </>
  )
}

interface LoadedProps {
  subjectId: string
  data: TopicRankingResponse
  composed: Recommendations
  /** Students needed on each side for a topic to be listed for reinforcement. */
  minimum: number
}

function Loaded({ subjectId, data, composed, minimum }: LoadedProps) {
  const heading = useFocusOnMount<HTMLHeadingElement>()
  const empty = data.topics_defined === 0 || data.window.weeks === 0
  return (
    <div className="flex flex-col gap-6">
      <Link className="text-sm text-slate-900 underline" to={`/subjects/${subjectId}`}>
        {strings.signals.back}
      </Link>
      <h1 ref={heading} tabIndex={-1} className="text-2xl font-bold">
        {text.title}
      </h1>
      <div className={`${BOX} flex flex-col gap-1`}>
        <p>{text.experimental}</p>
        <p className="font-medium">{text.decision}</p>
      </div>
      {data.window.weeks > 0 ? (
        <p className="text-sm text-slate-600">
          {strings.activity.window(formatDay(data.window.start), formatDay(data.window.end))}
        </p>
      ) : null}
      {data.topics_defined === 0 ? <p className={BOX}>{material.noTopics}</p> : null}
      {data.topics_defined > 0 && data.window.weeks === 0 ? (
        <p role="status" className={BOX}>
          {strings.activity.noWeeks}
        </p>
      ) : null}
      {empty ? null : <Suggestions subjectId={subjectId} composed={composed} />}
      <div className="flex flex-col gap-2 text-sm">
        <p>{text.absence(minimum)}</p>
        <p>{text.limits}</p>
        <p>{text.anonymity}</p>
      </div>
      <LeftOutDocuments data={data} />
    </div>
  )
}
