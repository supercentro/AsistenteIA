import { useCallback, useContext, useEffect, useRef, useState } from 'react'
import { NavLink, Outlet, useMatch } from 'react-router-dom'
import { useCachedSubjectName } from '../hooks/useCachedSubjectName'
import { signOut, useSession } from '../hooks/useSession'
import { SubjectUnavailableContext } from '../hooks/useSubjectUnavailable'
import { mainDestinations, subjectDestinations, type Destination } from '../lib/navigation'
import { strings } from '../lib/strings.es'
import { FOCUS_RING } from '../lib/styles'
import { Icon } from './icons'
import { ThemeSelect } from './ThemeSelect'
import { SidebarContext } from './sidebarContext'

const ITEM = `flex min-h-11 items-center gap-3 rounded-control px-3 text-sm font-medium text-ink hover:bg-canvas ${FOCUS_RING}`
const LINK = `${ITEM} aria-[current=page]:bg-accent-soft aria-[current=page]:font-semibold aria-[current=page]:text-accent aria-[current=page]:shadow-[inset_3px_0_0_var(--color-accent)]`
const ICON_BUTTON = `min-h-11 min-w-11 items-center justify-center rounded-control text-ink hover:bg-canvas ${FOCUS_RING}`

interface NavListProps {
  items: readonly Destination[]
  collapsed: boolean
  onChoose: () => void
}

function NavList({ items, collapsed, onChoose }: NavListProps) {
  return (
    // Not a list on purpose: the lists of a screen stay the only ones in the document.
    <div className="flex flex-col gap-1">
      {items.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          end={item.end}
          className={`${LINK} ${collapsed ? 'md:justify-center md:px-0' : ''}`}
          title={collapsed ? item.label : undefined}
          onClick={onChoose}
        >
          <Icon name={item.icon} />
          <span className={collapsed ? 'md:sr-only' : undefined}>{item.label}</span>
        </NavLink>
      ))}
    </div>
  )
}

/**
 * Frame of every authenticated screen: the navigation of the role (a side column from 768 px, a
 * menu below), the theme, sign-out and the content. It sends no request of its own.
 */
export function AppShell() {
  const { user } = useSession()
  const role = user?.role
  const [collapsed, setCollapsed] = useContext(SidebarContext)
  const [open, setOpen] = useState(false)
  const menu = useRef<HTMLButtonElement>(null)

  const match = useMatch('/subjects/:subjectId/*')
  const subjectId = role === 'admin' ? null : (match?.params.subjectId ?? null)
  const cachedName = useCachedSubjectName(user?.id ?? '', subjectId)
  const [unavailable, setUnavailable] = useState(0)
  const report = useCallback(() => {
    setUnavailable((count) => count + 1)
    return () => setUnavailable((count) => count - 1)
  }, [])

  // On the narrow menu the chosen link disappears: the focus goes back to the control. A screen
  // that focuses its own heading does so afterwards.
  const close = () => {
    if (!open) return
    setOpen(false)
    menu.current?.focus()
  }
  useEffect(() => {
    if (!open) return undefined
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key !== 'Escape') return
      setOpen(false)
      menu.current?.focus()
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [open])
  const toggle = collapsed ? strings.nav.expand : strings.nav.collapse
  const groupName = (unavailable === 0 ? cachedName : null) ?? strings.nav.thisSubject
  const main = mainDestinations(role)
  const inSubject = subjectId ? subjectDestinations(role, subjectId) : []

  return (
    <div className="min-h-screen bg-canvas text-ink md:flex">
      <header
        className={`border-b border-line bg-surface md:sticky md:top-0 md:flex md:h-screen md:shrink-0 md:flex-col md:overflow-y-auto md:border-r md:border-b-0 ${collapsed ? 'md:w-24' : 'md:w-60'}`}
      >
        <div
          className={`flex items-center justify-between gap-2 px-4 py-2 ${collapsed ? 'md:flex-col md:px-2' : ''}`}
        >
          <p
            className={`flex items-center gap-2 text-xl font-bold text-ink ${collapsed ? 'md:sr-only' : ''}`}
          >
            <span aria-hidden="true" className="h-7 w-1 rounded-full bg-accent" />
            {strings.app.name}
          </p>
          <button
            ref={menu}
            type="button"
            className={`inline-flex gap-2 px-3 text-sm font-medium md:hidden ${ICON_BUTTON}`}
            aria-expanded={open}
            aria-controls="app-navigation"
            onClick={() => setOpen(!open)}
          >
            <Icon name="menu" />
            {strings.nav.menu}
          </button>
          <button
            type="button"
            className={`hidden md:inline-flex ${ICON_BUTTON}`}
            aria-expanded={!collapsed}
            aria-controls="app-navigation"
            aria-label={toggle}
            title={toggle}
            onClick={() => setCollapsed(!collapsed)}
          >
            <Icon name={collapsed ? 'expand' : 'collapse'} />
          </button>
        </div>
        <div
          id="app-navigation"
          className={`${open ? 'flex' : 'hidden'} flex-col gap-4 px-2 pb-3 md:flex md:flex-1`}
        >
          {main.length > 0 ? (
            <nav aria-label={strings.nav.label}>
              {role === 'admin' ? (
                <p
                  className={`px-3 pb-1 text-xs font-semibold tracking-wide text-ink-muted uppercase ${collapsed ? 'md:sr-only' : ''}`}
                >
                  {strings.nav.administration}
                </p>
              ) : null}
              <NavList items={main} collapsed={collapsed} onChoose={close} />
            </nav>
          ) : null}
          {inSubject.length > 0 ? (
            <nav
              aria-labelledby="app-navigation-subject"
              className="flex flex-col gap-1 border-t border-line pt-3"
            >
              <p
                id="app-navigation-subject"
                className={`px-3 text-sm text-ink-muted [overflow-wrap:anywhere] ${collapsed ? 'md:sr-only' : ''}`}
              >
                <bdi>{groupName}</bdi>
              </p>
              <NavList items={inSubject} collapsed={collapsed} onChoose={close} />
            </nav>
          ) : null}
          <div className="flex flex-col gap-2 border-t border-line pt-3 md:mt-auto">
            {user ? (
              <p
                className={`px-3 text-sm text-ink-muted [overflow-wrap:anywhere] ${collapsed ? 'md:sr-only' : ''}`}
              >
                {strings.nav.signedInAs(user.name)}
              </p>
            ) : null}
            <ThemeSelect
              compact={collapsed}
              className={collapsed ? 'px-3 md:justify-center md:px-0' : 'px-3'}
            />
            <button
              type="button"
              className={`${ITEM} ${collapsed ? 'md:justify-center md:px-0' : ''}`}
              title={collapsed ? strings.nav.signOut : undefined}
              onClick={() => void signOut()}
            >
              <Icon name="signOut" />
              <span className={collapsed ? 'md:sr-only' : undefined}>{strings.nav.signOut}</span>
            </button>
          </div>
        </div>
      </header>
      <main className="min-w-0 flex-1 px-4 py-4 md:px-6">
        {/* No maximum width: each screen lays its blocks out in the space there is. */}
        <div>
          <SubjectUnavailableContext.Provider value={report}>
            <Outlet />
          </SubjectUnavailableContext.Provider>
        </div>
      </main>
    </div>
  )
}
