import { barWidth } from '../lib/activityFormat'
import { formatCount, orUnknown } from '../lib/usageFormat'

export interface BarColumn {
  label: string
  format?: (value: number) => string
  /** False for a figure that is only read, with no bar. */
  bar?: boolean
}

export interface BarRow {
  key: string
  label: string
  values: (number | null)[]
}

interface BarTableProps {
  caption: string
  rowHeading: string
  columns: BarColumn[]
  rows: BarRow[]
}

/**
 * A chart that is its own table: the bars are decorative and share one scale, the values are text.
 * An unknown value gets its label and no bar.
 */
export function BarTable({ caption, rowHeading, columns, rows }: BarTableProps) {
  const maximum = Math.max(
    0,
    ...rows.flatMap((row) =>
      row.values.map((value, index) => (columns[index]?.bar === false ? 0 : (value ?? 0))),
    ),
  )
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-left text-sm">
        <caption className="mb-2 text-left text-lg font-semibold">{caption}</caption>
        <thead>
          <tr className="border-b border-line bg-head text-ink-muted">
            <th scope="col" className="px-3 py-2 font-medium">
              {rowHeading}
            </th>
            {columns.map((column) => (
              <th key={column.label} scope="col" className="px-3 py-2 font-medium">
                {column.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key} className="border-b border-line">
              <th scope="row" className="px-3 py-2 font-normal whitespace-nowrap">
                {row.label}
              </th>
              {columns.map((column, index) => {
                const value = row.values[index] ?? null
                return (
                  <td key={column.label} className="px-3 py-2">
                    <span className="block whitespace-nowrap tabular-nums">
                      {orUnknown(value, column.format ?? formatCount)}
                    </span>
                    {column.bar === false || value === null ? null : (
                      <span aria-hidden="true" className="mt-1 block h-2 min-w-16">
                        <span
                          data-bar
                          className="block h-2 rounded-r bg-accent"
                          style={{ width: barWidth(value, maximum) }}
                        />
                      </span>
                    )}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
