import { useQuery } from '@tanstack/react-query'
import { preferenceService } from '../services/preferenceService'
import type { PreferencesResponse } from '../types/api'

/** Server data of a subject; the key includes the user so no other session can read it. */
export const preferencesKey = (userId: string, subjectId: string) =>
  ['preferences', userId, subjectId] as const

/** The stored choices of one subject. Nothing is kept in the browser outside this cache. */
export function usePreferences(userId: string, subjectId: string, enabled: boolean) {
  return useQuery<PreferencesResponse>({
    queryKey: preferencesKey(userId, subjectId),
    queryFn: () => preferenceService.get(subjectId),
    enabled,
    staleTime: 0,
    refetchOnMount: 'always',
  })
}
