import type { HTMLAttributes } from 'react'
import { PANEL } from '../lib/styles'

interface CardProps extends HTMLAttributes<HTMLElement> {
  as?: 'div' | 'li' | 'section'
}

export function Card({ as: Element = 'div', className = '', ...rest }: CardProps) {
  return <Element className={`${PANEL} ${className}`} {...rest} />
}
