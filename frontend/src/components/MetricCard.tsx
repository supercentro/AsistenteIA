import type { ReactNode } from 'react'
import { Icon, type IconName } from './icons'

interface MetricCardProps {
  label: string
  icon: IconName
  children: ReactNode
}

/** A label and its value as a term and its definition, so the pair is read together. */
export function MetricCard({ label, icon, children }: MetricCardProps) {
  return (
    <div className="grid min-w-0 grid-cols-[auto_minmax(0,1fr)] items-center gap-x-3 rounded-card border border-line bg-surface px-3 py-3 shadow-xs">
      <span aria-hidden="true" className="row-span-2 text-accent [&>svg]:h-7 [&>svg]:w-7">
        <Icon name={icon} />
      </span>
      <dt className="text-xs font-medium text-ink-muted">{label}</dt>
      <dd className="text-xl leading-tight font-bold break-words text-ink">{children}</dd>
    </div>
  )
}
