import type { ReactNode } from 'react'

type AlertVariant = 'error' | 'success' | 'info'

interface AlertProps {
  variant: AlertVariant
  children: ReactNode
}

const STYLES: Record<AlertVariant, string> = {
  error: 'border-danger-line bg-danger-soft text-danger-ink',
  success: 'border-success-line bg-success-soft text-success-ink',
  info: 'border-info-line bg-info-soft text-info-ink',
}

/** Content is always rendered as React text, never as markup. */
export function Alert({ variant, children }: AlertProps) {
  return (
    <div
      role={variant === 'error' ? 'alert' : 'status'}
      className={`break-words rounded-control border px-4 py-3 text-sm ${STYLES[variant]}`}
    >
      {children}
    </div>
  )
}
