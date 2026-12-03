import { useMutation, useQueryClient } from '@tanstack/react-query'
import { getSnapshot } from '../lib/session'
import { preferenceService } from '../services/preferenceService'
import type { PreferencesResponse, PreferencesUpdate } from '../types/api'
import { preferencesKey } from './usePreferences'

/**
 * Replaces the choices of a subject. The answer updates the cache only if the session that sent
 * the request is still the open one, so a late answer never reaches another person's panel.
 */
export function useSavePreferences(userId: string, subjectId: string) {
  const queryClient = useQueryClient()
  return useMutation<PreferencesResponse, Error, PreferencesUpdate, { token: string | null }>({
    onMutate: () => ({ token: getSnapshot().token }),
    mutationFn: (update) => preferenceService.replace(subjectId, update),
    onSuccess: async (stored, _update, context) => {
      if (context?.token == null || context.token !== getSnapshot().token) {
        return
      }
      await queryClient.cancelQueries({ queryKey: preferencesKey(userId, subjectId) })
      queryClient.setQueryData<PreferencesResponse>(preferencesKey(userId, subjectId), stored)
    },
  })
}
