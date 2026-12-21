import { PANEL } from '../lib/styles'
import { useEffect, useRef, useState } from 'react'
import { useDeleteAccount } from '../hooks/useDeleteAccount'
import { ApiError, messageFor } from '../lib/apiError'
import { outcomeUnknown } from '../lib/outcome'
import { strings } from '../lib/strings.es'
import type { User } from '../types/api'
import { Alert } from './Alert'
import { ConfirmPanel } from './ConfirmPanel'
import { FormField } from './FormField'

const text = strings.account.deletion

function failureText(error: Error): string | null {
  if (!(error instanceof ApiError)) {
    return strings.errors.unknown
  }
  if (error.status === 401) {
    // The session ends and the router leaves the page: never flash an error for it.
    return null
  }
  if (outcomeUnknown(error)) {
    return text.unknownOutcome
  }
  if (error.status === 403 && error.code === 'PASSWORD_CONFIRMATION_FAILED') {
    return text.wrongPassword
  }
  if (error.status === 429) {
    return text.tooManyAttempts(error.retryAfterSeconds)
  }
  if (error.status === 409) {
    return text.hasSubjects
  }
  return messageFor(error)
}

/**
 * Deletes the account. The password is typed here, handed to the request and forgotten at once: it
 * is not kept after sending and a retry asks for it again. Nothing is stored in the browser.
 */
export function DeleteAccountSection({ user }: { user: User }) {
  const deletion = useDeleteAccount()
  const [password, setPassword] = useState('')
  const fieldRef = useRef<HTMLInputElement>(null)

  // The field is disabled while the request is in flight, which drops the focus: after a refusal
  // the person is sent back to it to type the password again.
  useEffect(() => {
    if (deletion.isError) {
      fieldRef.current?.focus()
    }
  }, [deletion.isError])

  function onConfirm() {
    if (deletion.isPending || password === '') {
      return
    }
    const typed = password
    setPassword('')
    deletion.submit(typed)
  }

  const message = deletion.error ? failureText(deletion.error) : null

  return (
    <section aria-labelledby="deletion-heading" className={`${PANEL} flex flex-col gap-3`}>
      <h2 id="deletion-heading" className="text-lg font-semibold">
        {text.heading}
      </h2>
      {message ? <Alert variant="error">{message}</Alert> : null}
      <ConfirmPanel
        id="account"
        triggerLabel={text.action}
        question={text.question}
        body={user.role === 'student' ? text.bodyStudent : text.bodyTeacher}
        confirmLabel={text.confirm}
        workingLabel={text.working}
        cancelLabel={text.cancel}
        pending={deletion.isPending}
        busy={deletion.isPending}
        confirmDisabled={password === ''}
        onCancel={() => setPassword('')}
        onConfirm={onConfirm}
      >
        <FormField
          ref={fieldRef}
          name="current-password"
          label={text.passwordLabel}
          type="password"
          autoComplete="current-password"
          maxLength={128}
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          disabled={deletion.isPending}
        />
      </ConfirmPanel>
    </section>
  )
}
