import { useState } from 'react'
import { strings } from '../lib/strings.es'
import { FOCUS_RING } from '../lib/styles'
import { currentTheme, isThemeChoice, setTheme } from '../lib/theme'

const CHOICES = ['system', 'light', 'dark'] as const

interface ThemeSelectProps {
  className?: string
  /** Hides the visible label (it stays the accessible name), for a narrow column. */
  compact?: boolean
}

export function ThemeSelect({ className = '', compact = false }: ThemeSelectProps) {
  const [choice, setChoice] = useState(currentTheme)

  return (
    <label className={`flex items-center gap-2 text-sm text-ink-muted ${className}`}>
      <span className={compact ? 'md:sr-only' : undefined}>{strings.theme.label}</span>
      <select
        value={choice}
        onChange={(event) => {
          const next = event.target.value
          if (!isThemeChoice(next)) return
          setTheme(next)
          setChoice(next)
        }}
        className={`min-h-11 min-w-0 max-w-full rounded-control border border-control-line bg-surface px-2 text-ink ${compact ? 'md:w-full md:px-0 md:text-xs' : ''} ${FOCUS_RING}`}
      >
        {CHOICES.map((value) => (
          <option key={value} value={value}>
            {strings.theme[value]}
          </option>
        ))}
      </select>
    </label>
  )
}
