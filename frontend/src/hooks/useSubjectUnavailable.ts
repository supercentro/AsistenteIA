import { createContext, useContext, useLayoutEffect } from 'react'

/** Registers a view that says the subject is not available; returns how to take it back. */
export type ReportUnavailable = () => () => void

export const SubjectUnavailableContext = createContext<ReportUnavailable | null>(null)

/**
 * For the "not available" and "not allowed" views: while one is shown the navigation must not name
 * the subject, even if the name was loaded before access was lost.
 */
export function useSubjectUnavailable(): void {
  const report = useContext(SubjectUnavailableContext)
  useLayoutEffect(() => report?.(), [report])
}
