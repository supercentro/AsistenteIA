import { useState } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'
import { Alert } from '../components/Alert'
import { Button } from '../components/Button'
import { ErrorState } from '../components/ErrorState'
import { PolicyView } from '../components/PolicyView'
import { DEFAULT_HOME } from '../components/RedirectIfAuthenticated'
import { useAcceptConsent } from '../hooks/useAcceptConsent'
import { useFocusOnMount } from '../hooks/useFocusOnMount'
import { signOut, useSession } from '../hooks/useSession'
import { useStoredProfile } from '../hooks/useStoredProfile'
import { ApiError, messageFor } from '../lib/apiError'
import { isHeldForConsent } from '../lib/consent'
import { PRIVACY_POLICY_VERSION } from '../lib/privacyPolicy'
import { safeReturnTarget } from '../lib/returnTarget'
import { strings } from '../lib/strings.es'
import type { User } from '../types/api'

function returnTarget(state: unknown): string {
  const from = safeReturnTarget((state as { from?: unknown } | null)?.from)
  return from === null || from.startsWith('/consent') ? DEFAULT_HOME : from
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
    return <Navigate to={returnTarget(location.state)} replace />
  }

  const error = accept.error
  const versionRejected = error instanceof ApiError && error.code === 'INVALID_CONSENT_VERSION'

  return (
    <main className="mx-auto flex max-w-2xl flex-col gap-4 px-4 py-8">
      <h1 ref={heading} tabIndex={-1} className="text-2xl font-bold text-slate-900">
        {strings.consent.title}
      </h1>
      <Alert variant="info">{reason(accepted, stored)}</Alert>
      <PolicyView />
      <a
        className="text-sm text-slate-900 underline"
        href="/privacy"
        target="_blank"
        rel="noopener noreferrer"
      >
        {strings.consent.policyLink}
      </a>
      <Link className="text-sm text-slate-900 underline" to="/account">
        {strings.consent.account}
      </Link>
      {versionRejected ? <Alert variant="error">{strings.consent.versionChanged}</Alert> : null}
      {error && !versionRejected ? (
        <ErrorState
          message={error instanceof ApiError ? messageFor(error) : strings.errors.unknown}
          onRetry={() => accept.mutate()}
        />
      ) : null}
      <label className="flex items-start gap-3 text-sm text-slate-900">
        <input
          type="checkbox"
          checked={ticked}
          onChange={(event) => setTicked(event.target.checked)}
          className="mt-1 h-5 w-5 rounded border-slate-400 focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-900"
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
