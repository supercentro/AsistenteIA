import type { ReactNode } from 'react'
import { useFocusOnMount } from '../hooks/useFocusOnMount'
import { PageHeader } from './PageHeader'

interface FocusHeadingProps {
  title: string
  crumbs?: ReactNode
  /** Short text under the title. */
  children?: ReactNode
}

/** The page header, focused once when it appears: mount it only when the page has its data. */
export function FocusHeading({ title, crumbs, children }: FocusHeadingProps) {
  const heading = useFocusOnMount<HTMLHeadingElement>()
  return (
    <PageHeader title={title} headingRef={heading} crumbs={crumbs}>
      {children}
    </PageHeader>
  )
}
