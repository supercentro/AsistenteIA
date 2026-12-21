import { useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import { useStoredProfile } from '../hooks/useStoredProfile'
import { useWithdrawConsent } from '../hooks/useWithdrawConsent'
import { ApiError, messageFor } from '../lib/apiError'
import { outcomeUnknown } from '../lib/outcome'
import { markConsentStale } from '../lib/session'
import { strings } from '../lib/strings.es'
import type { User } from '../types/api'
import { Alert } from './Alert'
import { Button } from './Button'
import { ConfirmPanel } from './ConfirmPanel'
import { ErrorState } from './ErrorState'
import { LoadingState } from './LoadingState'
import { STANDALONE_LINK, PANEL } from '../lib/styles'

const text = strings.account.consent

/** State of the consent as the server stores it, and the action to withdraw it. */
export function ConsentSection({ user }: { user: User }) {
  const profile = useStoredProfile(user.id)
  const withdrawal = useWithdrawConsent(user.id)
  const isStudent = user.role === 'student'
  const doneRef = useRef<HTMLDivElement>(null)
  const headingRef = useRef<HTMLHeadingElement>(null)

  // The confirmation controls disappear on success: keep the focus on what replaces them.
  useEffect(() => {
    if (withdrawal.isSuccess) {
      doneRef.current?.focus()
    }
  }, [withdrawal.isSuccess])

  const error = withdrawal.error
  // A 401 ends the session and the router leaves the page: never flash an error for it.
  const showError = error !== null && !(error instanceof ApiError && error.status === 401)
  const unknown = error !== null && showError && outcomeUnknown(error)

  function onConfirm() {
    if (!withdrawal.isPending) {
      withdrawal.mutate()
    }
  }

  function check() {
    // The button disappears: keep the focus on the section whose state is being read again.
    headingRef.current?.focus()
    withdrawal.reset()
    void profile.refetch()
  }

  let content
  if (profile.isError && !profile.isFetching) {
    content = <ErrorState message={text.loadError} onRetry={() => void profile.refetch()} />
  } else if (!profile.isFetchedAfterMount || !profile.data) {
    content = <LoadingState label={text.loading} />
  } else {
    const stored = profile.data
    const version = stored.consent_version
    content = (
      <>
        <p className="text-sm">
          {version !== null
            ? text.recorded(version)
            : stored.consent_withdrawn_at
              ? text.withdrawn
              : text.none}
        </p>
        {version !== null ? (
          <ConfirmPanel
            destructive={false}
            id="consent"
            triggerLabel={text.action}
            question={text.question}
            body={isStudent ? text.bodyStudent : text.bodyTeacher}
            confirmLabel={text.confirm}
            workingLabel={text.working}
            cancelLabel={text.cancel}
            pending={withdrawal.isPending}
            busy={withdrawal.isPending || unknown}
            onConfirm={onConfirm}
          />
        ) : isStudent && stored.consent_withdrawn_at ? (
          <p>
            {/* The session copy may not know of a withdrawal made elsewhere or never confirmed:
                following the link is the person's own action, so hold them as the server does. */}
            <Link className={STANDALONE_LINK} to="/consent" onClick={markConsentStale}>
              {text.acceptAgain}
            </Link>
          </p>
        ) : null}
      </>
    )
  }

  return (
    <section aria-labelledby="consent-heading" className={`${PANEL} flex flex-col gap-3`}>
      <h2 id="consent-heading" ref={headingRef} tabIndex={-1} className="text-lg font-semibold">
        {text.heading}
      </h2>
      {unknown ? (
        <div className="flex flex-col items-start gap-2">
          <Alert variant="error">{text.unknownOutcome}</Alert>
          <Button variant="secondary" onClick={check}>
            {text.check}
          </Button>
        </div>
      ) : null}
      {showError && !unknown ? (
        <Alert variant="error">
          {error instanceof ApiError ? messageFor(error) : strings.errors.unknown}
        </Alert>
      ) : null}
      {withdrawal.isSuccess ? (
        <div ref={doneRef} tabIndex={-1}>
          <Alert variant="success">{isStudent ? text.doneStudent : text.doneTeacher}</Alert>
        </div>
      ) : null}
      {content}
    </section>
  )
}
