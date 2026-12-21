import { Fragment } from 'react'
import { Link } from 'react-router-dom'
import { useCachedSubjectName } from '../hooks/useCachedSubjectName'
import { useSession } from '../hooks/useSession'
import { strings } from '../lib/strings.es'
import { FOCUS_RING } from '../lib/styles'

export interface Crumb {
  to: string
  label: string
  /** Accessible name when it says more than the visible label, which it must contain. */
  name?: string
}

interface BreadcrumbsProps {
  /** The screen shown; absent on the first screen of a subject. */
  current?: string
  /** Set on screens of one subject: adds its level, named from what is already loaded. */
  subjectId?: string
  /** Levels between the subject and the current screen. */
  via?: readonly Crumb[]
}

const CRUMB = `inline-flex min-h-11 max-w-full items-center rounded-control text-accent underline-offset-4 hover:underline [overflow-wrap:anywhere]! ${FOCUS_RING}`

/** The way to the current screen. It sends no request: the subject name comes from the cache. */
export function Breadcrumbs({ current, subjectId, via = [] }: BreadcrumbsProps) {
  const { user } = useSession()
  const cached = useCachedSubjectName(user?.id ?? '', subjectId ?? null)
  const subjectName = cached ?? strings.nav.thisSubject
  const home = user?.role === 'student' ? '/chat' : ''
  const levels: Crumb[] = [
    { to: '/subjects', label: strings.materials.crumbSubjects, name: strings.materials.back },
    ...(subjectId && current !== undefined
      ? [{ to: `/subjects/${subjectId}${home}`, label: subjectName }]
      : []),
    ...via,
  ]
  return (
    // Not a list on purpose: the lists of a screen stay the only ones in the document.
    <nav
      aria-label={strings.nav.breadcrumb}
      className="flex min-w-0 flex-wrap items-center gap-x-2 text-sm"
    >
      {levels.map((level, index) => (
        <Fragment key={level.to}>
          {index > 0 ? <span aria-hidden="true">/</span> : null}
          <Link className={CRUMB} to={level.to} aria-label={level.name}>
            <bdi>{level.label}</bdi>
          </Link>
        </Fragment>
      ))}
      <span aria-hidden="true">/</span>
      <span aria-current="page" className="min-w-0 font-semibold [overflow-wrap:anywhere]">
        <bdi>{current ?? subjectName}</bdi>
      </span>
    </nav>
  )
}
