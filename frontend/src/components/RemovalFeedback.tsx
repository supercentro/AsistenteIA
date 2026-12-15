import { ApiError, messageFor } from '../lib/apiError'
import { outcomeUnknown } from '../lib/outcome'
import { strings } from '../lib/strings.es'
import { Alert } from './Alert'

const text = strings.practiceHistory.remove

/** What a deletion of saved practice says afterwards. */
export function RemovalFeedback({ error, done }: { error: Error | null; done: boolean }) {
  // A 401 ends the session and the router leaves the page: never flash an error for it.
  const failed = error !== null && !(error instanceof ApiError && error.status === 401)
  return (
    <>
      {failed ? (
        <Alert variant="error">
          {outcomeUnknown(error)
            ? text.unknownOutcome
            : error instanceof ApiError
              ? messageFor(error)
              : strings.errors.unknown}
        </Alert>
      ) : null}
      {done ? <Alert variant="success">{text.done}</Alert> : null}
    </>
  )
}
