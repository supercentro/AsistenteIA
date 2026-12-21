import { barWidth, formatDay } from '../lib/activityFormat'
import { strings } from '../lib/strings.es'
import type { ActivityResponse } from '../types/api'
import { ColumnChart } from './ColumnChart'
import { InsufficientData } from './InsufficientData'

const text = strings.activity

interface WeeklyQuestionsProps {
  weeks: ActivityResponse['questions']
}

/** The weeks as a table; the bar next to a shown count is decorative and hidden from readers. */
export function WeeklyQuestions({ weeks }: WeeklyQuestionsProps) {
  const maximum = Math.max(0, ...weeks.map((week) => week.count ?? 0))
  return (
    <>
      <div className="hidden md:block">
        <ColumnChart
          title={text.weekly.caption}
          series={[{ label: text.weekly.questions, tone: 'accent' }]}
          rows={weeks.map((week) => ({
            key: week.period_start,
            label: formatDay(week.period_start),
            values: [week.count],
          }))}
          unknown={text.insufficient}
        />
      </div>
      <div className="md:sr-only md:[&_.overflow-x-auto]:overflow-visible">
        <table className="w-full border-collapse text-left">
          <caption className="mb-2 text-left text-base font-semibold">
            {text.weekly.caption}
          </caption>
          <thead>
            <tr className="border-b border-line bg-head text-sm text-ink-muted">
              <th scope="col" className="px-3 py-2 font-medium">
                {text.weekly.week}
              </th>
              <th scope="col" className="px-3 py-2 font-medium">
                {text.weekly.questions}
              </th>
            </tr>
          </thead>
          <tbody>
            {weeks.map((week) => (
              <tr key={week.period_start} className="border-b border-line">
                <td className="px-3 py-2">{formatDay(week.period_start)}</td>
                <td className="px-3 py-2">
                  {week.count === null ? (
                    <InsufficientData />
                  ) : (
                    <span className="flex items-center gap-3">
                      <span className="w-10 tabular-nums">{week.count}</span>
                      <span aria-hidden="true" className="block h-2 flex-1 rounded bg-line">
                        <span
                          data-bar
                          aria-hidden="true"
                          className="block h-2 rounded bg-accent"
                          style={{ width: barWidth(week.count, maximum) }}
                        />
                      </span>
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
