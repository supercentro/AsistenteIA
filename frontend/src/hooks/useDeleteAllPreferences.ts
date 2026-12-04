import { useMutation, useQueryClient } from '@tanstack/react-query'
import { getSnapshot } from '../lib/session'
import { preferenceService } from '../services/preferenceService'

/** Removes the choices of every subject and drops what the cache holds about them. */
export function useDeleteAllPreferences(userId: string) {
  const queryClient = useQueryClient()
  return useMutation<void, Error, void, { token: string | null }>({
    onMutate: () => ({ token: getSnapshot().token }),
    mutationFn: () => preferenceService.removeAll(),
    onSuccess: async (_none, _variables, context) => {
      if (context?.token == null || context.token !== getSnapshot().token) {
        return
      }
      await queryClient.cancelQueries({ queryKey: ['preferences', userId] })
      queryClient.removeQueries({ queryKey: ['preferences', userId] })
    },
  })
}
