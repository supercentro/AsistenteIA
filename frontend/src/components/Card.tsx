import type { HTMLAttributes } from 'react'

interface CardProps extends HTMLAttributes<HTMLElement> {
  as?: 'div' | 'li' | 'section'
}

export function Card({ as: Element = 'div', className = '', ...rest }: CardProps) {
  return (
    <Element className={`rounded-card border border-line bg-surface p-4 ${className}`} {...rest} />
  )
}
