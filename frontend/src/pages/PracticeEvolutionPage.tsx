import { Breadcrumbs } from '../components/Breadcrumbs'
import { Link, useParams } from 'react-router-dom'
import { EvolutionChart } from '../components/EvolutionChart'
import { EvolutionTable } from '../components/EvolutionTable'
import { FocusHeading } from '../components/FocusHeading'
import { PracticeUnread } from '../components/PracticeUnread'
import { useEvolution } from '../hooks/useLearningProgress'
import { useSession } from '../hooks/useSession'
import { strings } from '../lib/strings.es'
import { PANEL, STANDALONE_LINK } from '../lib/styles'

const text = strings.learningProgress
const CARD = PANEL

/** Evolution and coverage of the student's own saved practice of one document. */
export default function PracticeEvolutionPage() {
  const { subjectId = '', documentId = '' } = useParams()
  const { user } = useSession()
  const evolution = useEvolution(user?.id ?? '', subjectId, documentId)

  // A failed later reading shows the error, never the figures of the earlier one as current.
  if (!evolution.data || evolution.isError) {
    return (
      <PracticeUnread
        error={evolution.error}
        missing={text.missing}
        retry={() => void evolution.refetch()}
      />
    )
  }
  const { filename, points, change_points: change, coverage } = evolution.data

  return (
    <div className="flex flex-col gap-4">
      <FocusHeading
        title={text.evolution.title(filename)}
        crumbs={
          <Breadcrumbs
            subjectId={subjectId}
            current={filename}
            via={[
              {
                to: `/subjects/${subjectId}/practice-history`,
                label: strings.practiceHistory.crumb,
              },
            ]}
          />
        }
      >
        <p className="max-w-[110ch] text-sm text-ink-muted">{text.notice}</p>
      </FocusHeading>
      <section className={`flex flex-col gap-2 ${CARD}`}>
        <p>
          {coverage.published === 0
            ? text.evolution.noPublished
            : text.evolution.coverage(coverage.answered, coverage.published)}
        </p>
        {coverage.published === 0 ? null : (
          <p className="text-sm text-ink-muted">{text.evolution.coverageNote}</p>
        )}
      </section>
      {points.length === 0 ? (
        <p className={CARD}>{text.evolution.empty}</p>
      ) : (
        <section className={`flex flex-col gap-3 ${CARD}`}>
          <EvolutionChart points={points} />
          <p className="font-medium">
            {change === null ? text.evolution.tooFew : text.evolution.change(change)}
          </p>
          <p className="text-sm text-ink-muted">{text.evolution.stored}</p>
          <EvolutionTable points={points} />
        </section>
      )}
      <Link
        className={`self-start ${STANDALONE_LINK}`}
        to={`/subjects/${subjectId}/practice-history`}
      >
        {text.evolution.history}
      </Link>
    </div>
  )
}
