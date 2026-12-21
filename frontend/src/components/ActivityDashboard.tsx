import { DEFAULT_WEEKS, formatDay } from '../lib/activityFormat'
import { strings } from '../lib/strings.es'
import { AUTO_GRID, PANEL } from '../lib/styles'
import type { ActivityResponse } from '../types/api'
import { CitedDocumentsTable } from './CitedDocumentsTable'
import { InsufficientData } from './InsufficientData'
import { MetricCard } from './MetricCard'
import { PrivacyNote } from './PrivacyNote'
import { ShareBar } from './ShareBar'
import { WeeklyQuestions } from './WeeklyQuestions'

const text = strings.activity

interface ActivityDashboardProps {
  data: ActivityResponse
}

/** Shows only what the response holds; nothing is derived, compared or ranked. */
export function ActivityDashboard({ data }: ActivityDashboardProps) {
  const noWeeks = data.window.weeks === 0
  const limited = !noWeeks && data.window.weeks < DEFAULT_WEEKS
  const nothingToShow = noWeeks || data.active_students === null
  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap gap-x-4 text-sm text-ink-muted">
        {noWeeks ? null : (
          <p className="font-medium">
            {text.window(formatDay(data.window.start), formatDay(data.window.end))}
          </p>
        )}
        <p>{text.wholeWeeksOnly}</p>
      </div>
      {limited ? (
        <p className="rounded-control border border-line bg-surface p-3 text-sm">{text.limited}</p>
      ) : null}
      <dl className={AUTO_GRID}>
        <MetricCard label={text.cards.enrolled} icon="people">
          {data.enrolled_students}
        </MetricCard>
        <MetricCard label={text.cards.active} icon="pulse">
          {data.active_students === null ? <InsufficientData /> : data.active_students}
        </MetricCard>
      </dl>
      {noWeeks ? null : <p className="text-xs text-ink-muted">{text.cards.activeNote}</p>}
      {nothingToShow ? (
        <p role="status" className={PANEL}>
          {noWeeks ? text.noWeeks : text.allSuppressed}
        </p>
      ) : (
        <div className="grid grid-cols-1 items-start gap-4 xl:grid-cols-[minmax(0,2fr)_minmax(18rem,1fr)]">
          <div className={PANEL}>
            <WeeklyQuestions weeks={data.questions} />
          </div>
          <section aria-labelledby="activity-shares" className={`${PANEL} flex flex-col gap-3`}>
            <h2 id="activity-shares" className="text-base font-semibold">
              {text.shares.heading}
            </h2>
            <dl className="flex flex-col gap-4">
              <ShareBar label={text.shares.noMaterial} share={data.no_material_rate} />
              <ShareBar
                label={text.shares.noCitedSource}
                note={text.shares.noCitedSourceNote}
                share={data.no_cited_source_rate}
              />
            </dl>
          </section>
          <div className={`${PANEL} xl:col-span-2`}>
            <CitedDocumentsTable documents={data.documents} />
          </div>
        </div>
      )}
      <PrivacyNote minimumGroup={data.minimum_group} />
    </div>
  )
}
