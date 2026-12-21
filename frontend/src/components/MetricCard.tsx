import type { ReactNode } from 'react'

interface MetricCardProps {
  label: string
  children: ReactNode
}

/** A label and its value as a term and its definition, so the pair is read together. */
export function MetricCard({ label, children }: MetricCardProps) {
  return (
    <div className="rounded-card border border-line bg-surface p-4">
      <dt className="text-sm text-ink-muted">{label}</dt>
      <dd className="mt-1 text-2xl font-semibold text-ink">{children}</dd>
    </div>
  )
}
