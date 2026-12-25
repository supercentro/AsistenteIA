import type { ReactNode } from 'react'
import { FOCUS_RING, TABLE_HEAD } from '../lib/styles'

interface QualityTableProps {
  caption: string
  /**
   * The caption is read but not shown when the section already has that heading: always, or only
   * from 768 px, where a chart above carries it.
   */
  hideCaption?: boolean | 'wide'
  headings: readonly string[]
  /** Columns, by position, whose figures are aligned to the right. */
  numeric?: readonly number[]
  rows: readonly { key: string; cells: readonly ReactNode[] }[]
}

const CAPTION = {
  false: 'px-4 py-3 text-left font-semibold',
  true: 'sr-only',
  wide: 'px-4 py-3 text-left font-semibold md:sr-only',
}

/** A table in a card. The first cell of a row names it. */
export function QualityTable({
  caption,
  hideCaption = false,
  headings,
  numeric = [],
  rows,
}: QualityTableProps) {
  const align = (at: number) => (numeric.includes(at) ? 'text-right tabular-nums' : 'text-left')
  return (
    // Focusable so that the keyboard can scroll a table wider than the screen.
    <div
      // A scrolling box has to be reachable by keyboard (WCAG 2.1.1).
      // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
      tabIndex={0}
      role="group"
      aria-label={caption}
      className={`overflow-x-auto rounded-card border border-line bg-surface ${FOCUS_RING}`}
    >
      <table className="w-full border-collapse text-sm">
        <caption className={CAPTION[String(hideCaption) as keyof typeof CAPTION]}>
          {caption}
        </caption>
        <thead>
          <tr className={`border-b border-line ${TABLE_HEAD}`}>
            {headings.map((heading, at) => (
              <th key={heading} scope="col" className={`px-4 py-2.5 font-semibold ${align(at)}`}>
                {heading}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key} className="border-b border-line last:border-b-0">
              {row.cells.map((cell, at) =>
                at === 0 ? (
                  <th
                    key={headings[at]}
                    scope="row"
                    className={`px-4 py-2.5 font-semibold whitespace-nowrap ${align(at)}`}
                  >
                    {cell}
                  </th>
                ) : (
                  <td key={headings[at]} className={`px-4 py-2.5 ${align(at)}`}>
                    {cell}
                  </td>
                ),
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
