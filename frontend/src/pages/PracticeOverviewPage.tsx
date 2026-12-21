import { Breadcrumbs } from '../components/Breadcrumbs'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Button } from '../components/Button'
import { EmptyState } from '../components/EmptyState'
import { FocusHeading } from '../components/FocusHeading'
import { PracticeUnread } from '../components/PracticeUnread'
import { useOverview } from '../hooks/useLearningProgress'
import { useSession } from '../hooks/useSession'
import { strings } from '../lib/strings.es'
import { OVERVIEW_PAGE_SIZE } from '../services/learningProgressService'
import { CARD_GRID, PANEL, STANDALONE_LINK } from '../lib/styles'

const text = strings.learningProgress
const CARD = PANEL

/** The subjects where the student saved practice, with their cumulative figure. */
export default function PracticeOverviewPage() {
  const { user } = useSession()
  const [offset, setOffset] = useState(0)
  const overview = useOverview(user?.id ?? '', offset)

  if (!overview.data || overview.isError) {
    return (
      <PracticeUnread
        error={overview.error}
        missing={text.missing}
        retry={() => void overview.refetch()}
      />
    )
  }
  const { items, total } = overview.data

  return (
    <div className="flex flex-col gap-4">
      <FocusHeading title={text.overview.title} crumbs={<Breadcrumbs current={text.link} />}>
        <p className="max-w-[110ch] text-sm text-ink-muted">{text.notice}</p>
      </FocusHeading>
      {total === 0 ? (
        <EmptyState message={text.overview.empty} />
      ) : (
        <>
          <ul aria-label={text.overview.listLabel} className={CARD_GRID}>
            {items.map((item) => (
              <li key={item.subject_id} className={`flex flex-col gap-1 ${CARD}`}>
                <p className="break-words font-medium [overflow-wrap:anywhere]">
                  {item.subject_name}
                </p>
                <p className="text-sm text-ink-muted">
                  {text.overview.summary(item.attempts, item.last_practised_at)}
                </p>
                <p>{text.overview.figure(item.correct, item.answered, item.percent)}</p>
                <Link
                  className={`self-start ${STANDALONE_LINK}`}
                  to={`/subjects/${item.subject_id}/practice-history`}
                >
                  {text.overview.open(item.subject_name)}
                </Link>
              </li>
            ))}
          </ul>
          {total > OVERVIEW_PAGE_SIZE ? (
            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant="secondary"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - OVERVIEW_PAGE_SIZE))}
              >
                {text.overview.newer}
              </Button>
              <span className="text-sm">
                {text.overview.range(offset + 1, offset + items.length, total)}
              </span>
              <Button
                variant="secondary"
                disabled={offset + OVERVIEW_PAGE_SIZE >= total}
                onClick={() => setOffset(offset + OVERVIEW_PAGE_SIZE)}
              >
                {text.overview.older}
              </Button>
            </div>
          ) : null}
        </>
      )}
    </div>
  )
}
