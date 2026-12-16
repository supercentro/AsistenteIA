import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { STANDALONE_LINK } from '../lib/styles'

interface PageHeaderProps {
  title: string
  back?: { to: string; label: string }
  /** Short text under the title. */
  children?: ReactNode
}

/** The way back, the single level-one heading of a page and its description. */
export function PageHeader({ title, back, children }: PageHeaderProps) {
  return (
    <div className="flex flex-col items-start gap-1">
      {back ? (
        <Link className={STANDALONE_LINK} to={back.to}>
          {back.label}
        </Link>
      ) : null}
      <h1 className="max-w-full break-words text-2xl font-semibold">{title}</h1>
      {children}
    </div>
  )
}
