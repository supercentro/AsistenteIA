import { useQuery } from '@tanstack/react-query'
import { authService } from '../services/authService'
import type { User } from '../types/api'

export const storedProfileKey = (userId: string) => ['profile', userId] as const

/**
 * The profile as the server stores it now, for screens that describe the consent. It is read again
 * every time such a screen opens and is deliberately not written to the session: the consent gate
 * keeps deciding from the session copy, so this read neither releases nor holds anybody. Use
 * `data` only once `isFetchedAfterMount` is true; before that it may be an older answer.
 */
export function useStoredProfile(userId: string, enabled = true) {
  return useQuery<User, Error>({
    queryKey: storedProfileKey(userId),
    queryFn: () => authService.me(),
    enabled,
    refetchOnMount: 'always',
    staleTime: 0,
  })
}
