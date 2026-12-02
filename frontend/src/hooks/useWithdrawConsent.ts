import { useMutation, useQueryClient } from '@tanstack/react-query'
import { getSnapshot, setUser } from '../lib/session'
import { consentService } from '../services/consentService'
import type { User } from '../types/api'
import { storedProfileKey } from './useStoredProfile'

/**
 * Withdraws the consent. On success the answer replaces both the stored profile of the page and the
 * session profile (so a student is held from then on), but only if the session that sent the
 * request is still the open one.
 */
export function useWithdrawConsent(userId: string) {
  const queryClient = useQueryClient()
  return useMutation<User, Error, void, { token: string | null }>({
    onMutate: () => ({ token: getSnapshot().token }),
    mutationFn: () => consentService.withdraw(),
    onSuccess: async (user, _variables, context) => {
      if (context?.token == null || context.token !== getSnapshot().token) {
        return
      }
      await queryClient.cancelQueries({ queryKey: storedProfileKey(userId) })
      queryClient.setQueryData<User>(storedProfileKey(userId), user)
      setUser(user)
    },
  })
}
