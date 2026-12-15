import { Link, useParams } from 'react-router-dom'
import { EvolutionChart } from '../components/EvolutionChart'
import { EvolutionTable } from '../components/EvolutionTable'
import { FocusHeading } from '../components/FocusHeading'
import { PracticeUnread } from '../components/PracticeUnread'
import { useEvolution } from '../hooks/useLearningProgress'
import { useSession } from '../hooks/useSession'
import { strings } from '../lib/strings.es'

const text = strings.learningProgress
const CARD = 'rounded-md border border-slate-200 bg-white p-4'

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
      <FocusHeading title={text.evolution.title(filename)} />
      <p className="text-sm text-slate-600">{text.notice}</p>
      <section className={`flex flex-col gap-2 ${CARD}`}>
        <p>
          {coverage.published === 0
            ? text.evolution.noPublished
            : text.evolution.coverage(coverage.answered, coverage.published)}
        </p>
        {coverage.published === 0 ? null : (
          <p className="text-sm text-slate-600">{text.evolution.coverageNote}</p>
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
          <p className="text-sm text-slate-600">{text.evolution.stored}</p>
          <EvolutionTable points={points} />
        </section>
      )}
      <Link className="self-start text-sm underline" to={`/subjects/${subjectId}/practice-history`}>
        {text.evolution.history}
      </Link>
    </div>
  )
}
