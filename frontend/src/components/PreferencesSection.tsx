import { useState } from 'react'
import { useDeleteAllPreferences } from '../hooks/useDeleteAllPreferences'
import { ApiError, messageFor } from '../lib/apiError'
import { outcomeUnknown } from '../lib/outcome'
import { strings } from '../lib/strings.es'
import { Alert } from './Alert'
import { ConfirmPanel } from './ConfirmPanel'

const text = strings.account.preferences

/**
 * Deletes the explanation preferences of every subject. It is offered to every student, with the
 * interface switch of the panel on or off (decision Q11): the backend deletion works either way.
 */
export function PreferencesSection({ userId }: { userId: string }) {
  const deletion = useDeleteAllPreferences(userId)
  const [done, setDone] = useState(false)

  function onConfirm() {
    if (deletion.isPending) {
      return
    }
    setDone(false)
    deletion.mutate(undefined, { onSuccess: () => setDone(true) })
  }

  const error = deletion.error
  // A 401 ends the session and the router leaves the page: never flash an error for it.
  const showError = error !== null && !(error instanceof ApiError && error.status === 401)

  return (
    <section aria-labelledby="preferences-heading" className="flex flex-col gap-3">
      <h2 id="preferences-heading" className="text-lg font-semibold">
        {text.heading}
      </h2>
      <p className="text-sm text-slate-700">{text.intro}</p>
      {showError ? (
        <Alert variant="error">
          {outcomeUnknown(error)
            ? text.unknownOutcome
            : error instanceof ApiError
              ? messageFor(error)
              : strings.errors.unknown}
        </Alert>
      ) : null}
      {done ? <Alert variant="success">{text.done}</Alert> : null}
      <ConfirmPanel
        id="preferences"
        triggerLabel={text.action}
        question={text.question}
        body={text.body}
        confirmLabel={text.confirm}
        workingLabel={text.working}
        cancelLabel={text.cancel}
        pending={deletion.isPending}
        busy={deletion.isPending}
        onConfirm={onConfirm}
      />
    </section>
  )
}
