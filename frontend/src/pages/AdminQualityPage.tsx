import { Link, useSearchParams } from 'react-router-dom'
import { EmptyState } from '../components/EmptyState'
import { ErrorState } from '../components/ErrorState'
import { LoadingState } from '../components/LoadingState'
import { PageHeader } from '../components/PageHeader'
import { QualityCases } from '../components/QualityCases'
import { QualityComparisonView } from '../components/QualityComparisonView'
import { QualityRuns } from '../components/QualityRuns'
import { QualitySummary } from '../components/QualitySummary'
import { Tabs } from '../components/Tabs'
import { useFocusOnMount } from '../hooks/useFocusOnMount'
import { useQualityRuns } from '../hooks/useRagQuality'
import { useSession } from '../hooks/useSession'
import { ApiError, messageFor } from '../lib/apiError'
import { strings } from '../lib/strings.es'
import { STANDALONE_LINK } from '../lib/styles'
import ForbiddenPage from './ForbiddenPage'

const text = strings.quality
const TABS = ['summary', 'runs', 'comparison', 'cases'] as const
type TabId = (typeof TABS)[number]

/** Stored judged results of the RAG for an administrator (change `ai-quality-dashboard`). */
export default function AdminQualityPage() {
  const { user } = useSession()
  const userId = user?.id ?? ''
  const heading = useFocusOnMount<HTMLHeadingElement>()
  const [params, setParams] = useSearchParams()
  const current: TabId = TABS.find((id) => id === params.get('tab')) ?? 'summary'
  const query = useQualityRuns(userId)
  const error = query.error instanceof ApiError ? query.error : null

  if (error?.status === 403) return <ForbiddenPage />

  function results() {
    if (error?.status === 404) return <EmptyState message={text.notEnabled} />
    if (query.isPending || error?.status === 401) return <LoadingState label={text.loading} />
    if (error || !query.data) {
      return (
        <ErrorState
          message={error ? messageFor(error) : strings.errors.unknown}
          onRetry={() => void query.refetch()}
        />
      )
    }
    const { runs, unreadable_count: unreadable } = query.data
    return (
      <>
        {unreadable > 0 ? (
          <p role="status" className="rounded-control border border-warning-line bg-surface p-4">
            {text.unreadable(unreadable)}
          </p>
        ) : null}
        {runs.length === 0 ? (
          <EmptyState message={text.noRuns} />
        ) : (
          <Tabs
            label={text.tabsLabel}
            items={TABS.map((id) => ({ id, label: text.tabs[id] }))}
            current={current}
            onSelect={(id) => setParams(id === 'summary' ? {} : { tab: id }, { replace: true })}
          >
            {current === 'summary' ? <QualitySummary runs={runs} /> : null}
            {current === 'runs' ? <QualityRuns runs={runs} /> : null}
            {current === 'comparison' ? (
              <QualityComparisonView userId={userId} runs={runs} />
            ) : null}
            {current === 'cases' ? <QualityCases userId={userId} runs={runs} /> : null}
          </Tabs>
        )}
      </>
    )
  }

  return (
    <div className="flex flex-col gap-2">
      <PageHeader
        title={text.title}
        headingRef={heading}
        crumbs={
          <nav
            aria-label={strings.nav.breadcrumb}
            className="flex flex-wrap items-center gap-2 text-sm"
          >
            <Link className={STANDALONE_LINK} to="/admin">
              {strings.admin.title}
            </Link>
            <span aria-hidden="true">/</span>
            <span aria-current="page">{text.title}</span>
          </nav>
        }
        actions={
          <p className="flex min-h-11 items-center gap-2 rounded-control border border-line bg-surface px-4 text-sm text-ink-muted">
            <span aria-hidden="true" className="h-2.5 w-2.5 rounded-full bg-accent" />
            {text.badge}
          </p>
        }
      >
        <p className="text-ink-muted">{text.subtitle}</p>
      </PageHeader>
      {results()}
    </div>
  )
}
