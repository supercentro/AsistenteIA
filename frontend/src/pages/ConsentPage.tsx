import { useState } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'
import { Alert } from '../components/Alert'
import { Button } from '../components/Button'
import { ErrorState } from '../components/ErrorState'
import { PolicyView } from '../components/PolicyView'
import { ThemeSelect } from '../components/ThemeSelect'
import { useAcceptConsent } from '../hooks/useAcceptConsent'
import { useFocusOnMount } from '../hooks/useFocusOnMount'
import { signOut, useSession } from '../hooks/useSession'
import { useStoredProfile } from '../hooks/useStoredProfile'
import { ApiError, messageFor } from '../lib/apiError'
import { isHeldForConsent } from '../lib/consent'
import { PRIVACY_POLICY_VERSION } from '../lib/privacyPolicy'
import { homeFor } from '../lib/home'
import { safeReturnTarget } from '../lib/returnTarget'
import { strings } from '../lib/strings.es'
import { STANDALONE_LINK } from '../lib/styles'
import type { User } from '../types/api'

function returnTarget(state: unknown, home: string): string {
  const from = safeReturnTarget((state as { from?: unknown } | null)?.from)
  return from === null || from.startsWith('/consent') ? home : from
}

/**
 * Why consent is asked. Someone who accepted before may have withdrawn or may face a new policy;
 * the session copy cannot tell them apart, so the stored profile decides and, without it, the text
 * claims neither.
 */
function reason(accepted: boolean, stored: User | undefined): string {
  if (!accepted) return strings.consent.firstTime
  if (!stored) return strings.consent.neutral
  return stored.consent_version === null && stored.consent_withdrawn_at
    ? strings.consent.withdrawn
    : strings.consent.changed
}

export default function ConsentPage() {
  const { user } = useSession()
  const location = useLocation()
  const heading = useFocusOnMount<HTMLHeadingElement>()
  const [ticked, setTicked] = useState(false)
  const accept = useAcceptConsent()
  const accepted = user !== null && user.consent_accepted_at !== null
  const profile = useStoredProfile(user?.id ?? '', accepted && isHeldForConsent(user))
  const stored = profile.isFetchedAfterMount && !profile.isError ? profile.data : undefined

  if (!isHeldForConsent(user)) {
    // Consent already current, a teacher, or just accepted: go on to the page that was wanted.
    return <Navigate to={returnTarget(location.state, homeFor(user?.role))} replace />
  }

  const error = accept.error
  const versionRejected = error instanceof ApiError && error.code === 'INVALID_CONSENT_VERSION'

  return (
    <main className="mx-auto flex max-w-2xl flex-col gap-4 px-4 py-8">
      <ThemeSelect className="self-end" />
      <h1 ref={heading} tabIndex={-1} className="text-2xl font-semibold">
        {strings.consent.title}
      </h1>
      <Alert variant="info">{reason(accepted, stored)}</Alert>
      <PolicyView />
      <a className={STANDALONE_LINK} href="/privacy" target="_blank" rel="noopener noreferrer">
        {strings.consent.policyLink}
      </a>
      <Link className={STANDALONE_LINK} to="/account">
        {strings.consent.account}
      </Link>
      {versionRejected ? <Alert variant="error">{strings.consent.versionChanged}</Alert> : null}
      {error && !versionRejected ? (
        <ErrorState
          message={error instanceof ApiError ? messageFor(error) : strings.errors.unknown}
          onRetry={() => accept.mutate()}
        />
      ) : null}
      <label className="flex min-h-11 items-center gap-3 text-sm">
        <input
          type="checkbox"
          checked={ticked}
          onChange={(event) => setTicked(event.target.checked)}
          className="h-5 w-5 shrink-0 accent-accent focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent"
        />
        <span>{strings.consent.checkbox(PRIVACY_POLICY_VERSION)}</span>
      </label>
      <div className="flex flex-wrap gap-3">
        <Button disabled={!ticked} pending={accept.isPending} onClick={() => accept.mutate()}>
          {accept.isPending ? strings.consent.accepting : strings.consent.accept}
        </Button>
        <Button variant="secondary" onClick={signOut}>
          {strings.consent.signOut}
        </Button>
      </div>
    </main>
  )
}
