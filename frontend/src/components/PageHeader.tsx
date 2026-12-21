import type { ReactNode, Ref } from 'react'

interface PageHeaderProps {
  title: ReactNode
  /** The way to the screen, above the title. */
  crumbs?: ReactNode
  /** Actions of the page, on the title row. */
  actions?: ReactNode
  /** For screens that move the focus to their heading. */
  headingRef?: Ref<HTMLHeadingElement>
  /** Short text under the title. */
  children?: ReactNode
}

/** The way there, the single level-one heading of a page, its actions and its description. */
export function PageHeader({ title, crumbs, actions, headingRef, children }: PageHeaderProps) {
  return (
    <div className="flex flex-col gap-1 border-b border-line pb-3">
      {crumbs}
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2">
        <h1
          ref={headingRef}
          tabIndex={headingRef ? -1 : undefined}
          className="min-w-0 text-[1.75rem] leading-tight font-bold [overflow-wrap:anywhere]"
        >
          {title}
        </h1>
        {actions ? (
          <div className="flex min-w-0 flex-wrap items-center gap-3">{actions}</div>
        ) : null}
      </div>
      {children}
    </div>
  )
}
