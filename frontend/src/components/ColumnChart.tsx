import { useEffect, useRef, useState } from 'react'
import { barWidth } from '../lib/activityFormat'
import { formatCount } from '../lib/usageFormat'
import { FOCUS_RING } from '../lib/styles'

export interface ColumnChartProps {
  title: string
  series: readonly { label: string; tone: 'accent' | 'alt' }[]
  /** `note`: what the point must not be read without, under its label. */
  rows: readonly {
    key: string
    label: string
    values: readonly (number | null)[]
    note?: string | undefined
  }[]
  /** Read in place of a value that was withheld or is not known. */
  unknown: string
  /** How a value is written; a count by default. */
  format?: (value: number) => string
  /** The top of the scale; the largest value by default. */
  scale?: number
}

const TONES = { accent: 'bg-accent', alt: 'bg-chart-alt' } as const
/** The width, in rem, that a period needs for its values, its date and the "unknown" text. */
const PERIOD_REM = 4.75

/**
 * The scrolling box of the plot: it starts at the latest period and, only while the periods do not
 * fit, it takes the focus so that the keyboard can scroll it.
 */
function useScrollingPlot(periods: number) {
  const box = useRef<HTMLDivElement>(null)
  const [overflows, setOverflows] = useState(false)
  useEffect(() => {
    const element = box.current
    if (!element) return
    const measure = () => {
      const scrolls = element.scrollWidth > element.clientWidth
      setOverflows(scrolls)
      if (scrolls) element.scrollLeft = element.scrollWidth
    }
    measure()
    // Also when a chart hidden on a narrow screen appears.
    if (typeof ResizeObserver === 'undefined') return
    const observer = new ResizeObserver(measure)
    observer.observe(element)
    return () => observer.disconnect()
  }, [periods])
  return { box, overflows }
}

/**
 * Columns drawn for the eye only: the table with the same values is what assistive technology reads
 * (and what a narrow screen shows). A missing value has no column, never a zero.
 */
export function ColumnChart({
  title,
  series,
  rows,
  unknown,
  format = formatCount,
  scale,
}: ColumnChartProps) {
  const maximum =
    scale ?? Math.max(0, ...rows.flatMap((row) => row.values.map((value) => value ?? 0)))
  const { box, overflows } = useScrollingPlot(rows.length)
  return (
    <div className="flex min-w-0 flex-col gap-3">
      <div aria-hidden="true" className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-base font-semibold">{title}</p>
        {series.length > 1 ? (
          <p className="flex flex-wrap gap-4 text-xs text-ink-muted">
            {series.map((entry) => (
              <span key={entry.label} className="flex items-center gap-1.5">
                <span className={`h-3 w-3 rounded-sm ${TONES[entry.tone]}`} />
                {entry.label}
              </span>
            ))}
          </p>
        ) : null}
      </div>
      <div
        ref={box}
        className={`overflow-x-auto rounded-control ${FOCUS_RING}`}
        {...(overflows ? { tabIndex: 0, role: 'group', 'aria-label': title } : {})}
      >
        <div
          data-plot
          aria-hidden="true"
          className="flex items-stretch gap-2"
          style={{ minWidth: `${rows.length * PERIOD_REM}rem` }}
        >
          {rows.map((row) => (
            <div key={row.key} className="flex min-w-0 flex-1 flex-col gap-1">
              <div className="flex h-44 items-end justify-center gap-0.5 border-b border-control-line">
                {series.map((entry, index) => {
                  const value = row.values[index] ?? null
                  if (value === null) {
                    return (
                      <span
                        key={entry.label}
                        className="min-w-0 flex-1 self-end pb-2 text-center text-xs text-ink-muted italic"
                      >
                        {unknown}
                      </span>
                    )
                  }
                  return (
                    <span
                      key={entry.label}
                      className="flex h-full max-w-16 min-w-0 flex-1 flex-col items-center justify-end gap-1"
                    >
                      <span className="text-xs font-semibold tabular-nums">{format(value)}</span>
                      <span
                        data-column
                        className={`block w-full rounded-t ${TONES[entry.tone]}`}
                        // At most 85 % of the plot, so that the value above the tallest one fits.
                        style={{ height: `calc(${barWidth(value, maximum)} * 0.85)` }}
                      />
                    </span>
                  )
                })}
              </div>
              <span className="h-4 text-center text-xs whitespace-nowrap text-ink-muted">
                {row.label}
              </span>
              {row.note ? (
                <span className="text-center text-xs font-semibold">{row.note}</span>
              ) : null}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
