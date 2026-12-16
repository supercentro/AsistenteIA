import { NavLink, Outlet } from 'react-router-dom'
import { signOut, useSession } from '../hooks/useSession'
import { llmUsageDashboardEnabled } from '../lib/features'
import { strings } from '../lib/strings.es'
import { Button } from './Button'

const LINK =
  'inline-flex min-h-11 items-center rounded-control px-3 text-sm font-medium text-ink hover:bg-canvas aria-[current=page]:bg-accent-soft aria-[current=page]:font-semibold aria-[current=page]:text-accent focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent'

/** Frame of every authenticated screen: banner, navigation of the role, sign-out and content. */
export function AppShell() {
  const { user } = useSession()

  return (
    <div className="min-h-screen bg-canvas text-ink">
      <header className="border-b border-line bg-surface">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-2">
          <p className="text-lg font-semibold text-accent">{strings.app.name}</p>
          {user?.role === 'admin' ? (
            llmUsageDashboardEnabled() ? (
              <nav aria-label={strings.nav.label} className="flex gap-1">
                <NavLink to="/admin/usage" className={LINK}>
                  {strings.nav.usage}
                </NavLink>
              </nav>
            ) : null
          ) : (
            <nav aria-label={strings.nav.label} className="flex gap-1">
              <NavLink to="/subjects" className={LINK}>
                {strings.nav.subjects}
              </NavLink>
              <NavLink to="/account" className={LINK}>
                {strings.nav.account}
              </NavLink>
            </nav>
          )}
          <div className="flex items-center gap-3">
            {user ? (
              <span className="max-w-[12rem] truncate text-sm text-ink-muted">
                {strings.nav.signedInAs(user.name)}
              </span>
            ) : null}
            <Button variant="ghost" onClick={() => void signOut()}>
              {strings.nav.signOut}
            </Button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-6">
        <Outlet />
      </main>
    </div>
  )
}
