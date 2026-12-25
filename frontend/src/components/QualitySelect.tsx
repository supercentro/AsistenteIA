import type { ReactNode } from 'react'
import { FIELD } from '../lib/styles'

interface QualitySelectProps {
  label: string
  value: string
  onChange: (value: string) => void
  children: ReactNode
}

export function QualitySelect({ label, value, onChange, children }: QualitySelectProps) {
  return (
    <label className="flex min-w-0 flex-col gap-1 text-sm font-medium text-ink">
      {label}
      <select
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className={`${FIELD} min-h-11 font-normal`}
      >
        {children}
      </select>
    </label>
  )
}
