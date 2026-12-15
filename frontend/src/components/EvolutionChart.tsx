import { strings } from '../lib/strings.es'
import type { EvolutionPoint } from '../types/api'

const text = strings.learningProgress.evolution

// Categorical slots 1 and 2 of the data-visualisation palette, validated for colour-blind
// separation. The orange is below 3:1 on white, so identity also rests on the dashed line, the
// square marker, the legend and the table with the same figures.
const CUMULATIVE = '#257de0'
const SESSION = '#f47230'
const SURFACE = '#ffffff'

const WIDTH = 320
const HEIGHT = 190
const LEFT = 40
const RIGHT = 12
const TOP = 10
const BOTTOM = 30
const MAX_TICKS = 6

const x = (index: number, count: number) =>
  count === 1 ? (LEFT + WIDTH - RIGHT) / 2 : LEFT + (index * (WIDTH - LEFT - RIGHT)) / (count - 1)
const y = (percent: number) => TOP + ((100 - percent) / 100) * (HEIGHT - TOP - BOTTOM)

function ticks(count: number): number[] {
  const step = Math.ceil(count / MAX_TICKS)
  const shown = Array.from({ length: Math.ceil(count / step) }, (_, i) => i * step)
  return shown.includes(count - 1) ? shown : [...shown.slice(0, -1), count - 1]
}

function line(points: EvolutionPoint[], value: (point: EvolutionPoint) => number): string {
  return points.map((point, i) => `${x(i, points.length)},${y(value(point))}`).join(' ')
}

function Swatch({ dashed, square, color }: { dashed: boolean; square: boolean; color: string }) {
  return (
    <svg aria-hidden="true" width="28" height="12" viewBox="0 0 28 12" className="shrink-0">
      <line
        x1="0"
        x2="28"
        y1="6"
        y2="6"
        stroke={color}
        strokeWidth="2"
        strokeDasharray={dashed ? '6 4' : undefined}
      />
      {square ? (
        <rect x="10" y="2" width="8" height="8" fill={color} stroke={SURFACE} strokeWidth="2" />
      ) : (
        <circle cx="14" cy="6" r="4" fill={color} stroke={SURFACE} strokeWidth="2" />
      )}
    </svg>
  )
}

/** Both results of every attempt on one 0 to 100 % axis; the table next to it has the same data. */
export function EvolutionChart({ points }: { points: EvolutionPoint[] }) {
  const count = points.length
  const first = points[0]?.cumulative_percent ?? 0
  const last = points[count - 1]?.cumulative_percent ?? 0
  return (
    <figure className="flex flex-col gap-2">
      <ul className="flex flex-col gap-1 text-sm">
        <li className="flex items-center gap-2">
          <Swatch dashed={false} square={false} color={CUMULATIVE} />
          <span>{text.legendCumulative}</span>
        </li>
        <li className="flex items-center gap-2">
          <Swatch dashed square color={SESSION} />
          <span>{text.legendSession}</span>
        </li>
      </ul>
      <svg
        role="img"
        aria-label={text.chartLabel(count, first, last)}
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        className="h-auto w-full"
      >
        {[0, 50, 100].map((percent) => (
          <g key={percent}>
            <line
              x1={LEFT}
              x2={WIDTH - RIGHT}
              y1={y(percent)}
              y2={y(percent)}
              stroke="#e2e8f0"
              strokeWidth="1"
            />
            <text x={LEFT - 6} y={y(percent) + 4} textAnchor="end" fontSize="12" fill="#475569">
              {percent} %
            </text>
          </g>
        ))}
        {ticks(count).map((index) => (
          <text
            key={index}
            x={x(index, count)}
            y={HEIGHT - 12}
            textAnchor="middle"
            fontSize="12"
            fill="#475569"
          >
            {index + 1}
          </text>
        ))}
        <text
          x={(LEFT + WIDTH - RIGHT) / 2}
          y={HEIGHT - 1}
          textAnchor="middle"
          fontSize="12"
          fill="#475569"
        >
          {text.axisAttempt}
        </text>
        {count > 1 ? (
          <>
            <polyline
              points={line(points, (p) => p.session_percent)}
              fill="none"
              stroke={SESSION}
              strokeWidth="2"
              strokeDasharray="6 4"
            />
            <polyline
              points={line(points, (p) => p.cumulative_percent)}
              fill="none"
              stroke={CUMULATIVE}
              strokeWidth="2"
            />
          </>
        ) : null}
        {points.map((point, index) => (
          <g key={point.attempt_id}>
            <title>
              {text.pointLabel(index + 1, point.session_percent, point.cumulative_percent)}
            </title>
            <rect
              x={x(index, count) - 4}
              y={y(point.session_percent) - 4}
              width="8"
              height="8"
              fill={SESSION}
              stroke={SURFACE}
              strokeWidth="2"
            />
            <circle
              cx={x(index, count)}
              cy={y(point.cumulative_percent)}
              r="4"
              fill={CUMULATIVE}
              stroke={SURFACE}
              strokeWidth="2"
            />
          </g>
        ))}
      </svg>
    </figure>
  )
}
