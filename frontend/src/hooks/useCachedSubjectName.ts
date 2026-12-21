import { notifyManager, useQueryClient } from '@tanstack/react-query'
import { useCallback, useSyncExternalStore } from 'react'
import type { Subject } from '../types/api'

/**
 * The name of a subject if this user's session already holds it, from the subject or from the
 * list. It only reads the cache: it creates no query and never asks the API.
 */
export function useCachedSubjectName(userId: string, subjectId: string | null): string | null {
  const client = useQueryClient()
  const subscribe = useCallback(
    (onChange: () => void) => client.getQueryCache().subscribe(notifyManager.batchCalls(onChange)),
    [client],
  )
  const read = () => {
    if (subjectId === null) return null
    const one = client.getQueryData<Subject>(['subject', userId, subjectId])
    const listed = client
      .getQueryData<Subject[]>(['subjects', userId])
      ?.find((item) => item.id === subjectId)
    return (one ?? listed)?.name ?? null
  }
  return useSyncExternalStore(subscribe, read, read)
}
