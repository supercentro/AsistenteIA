import { ApiError } from './apiError'

/** The request may have been applied although no confirmation arrived. */
export function outcomeUnknown(error: Error): boolean {
  return (
    error instanceof ApiError &&
    (error.kind === 'network' || error.kind === 'timeout' || error.status === 503)
  )
}
