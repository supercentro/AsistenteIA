import { strings } from '../lib/strings.es'
import type { EvolutionPoint } from '../types/api'

const text = strings.learningProgress.evolution.table

/** The same points as the chart, for the keyboard, screen readers and anyone who prefers figures. */
export function EvolutionTable({ points }: { points: EvolutionPoint[] }) {
  return (
    <table className="w-full table-fixed border-collapse text-left text-sm">
      <caption className="pb-2 text-left font-medium">{text.caption}</caption>
      <thead>
        <tr className="border-b border-slate-300">
          <th scope="col" className="w-14 py-1 pr-2 font-medium">
            {text.attempt}
          </th>
          <th scope="col" className="py-1 pr-2 font-medium">
            {text.date}
          </th>
          <th scope="col" className="py-1 pr-2 font-medium">
            {text.session}
          </th>
          <th scope="col" className="py-1 font-medium">
            {text.cumulative}
          </th>
        </tr>
      </thead>
      <tbody>
        {points.map((point, index) => (
          <tr key={point.attempt_id} className="border-b border-slate-200 align-top">
            <th scope="row" className="py-1 pr-2 font-normal">
              {index + 1}
            </th>
            <td className="break-words py-1 pr-2">{text.at(point.created_at)}</td>
            <td className="break-words py-1 pr-2">
              {text.sessionCell(point.correct, point.answered, point.session_percent)}
            </td>
            <td className="break-words py-1">
              {text.cumulativeCell(
                point.cumulative_correct,
                point.cumulative_answered,
                point.cumulative_percent,
              )}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
