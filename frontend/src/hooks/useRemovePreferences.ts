import { useMutation, useQueryClient } from '@tanstack/react-query'
import { getSnapshot } from '../lib/session'
import { preferenceService } from '../services/preferenceService'
import type { PreferencesResponse } from '../types/api'
import { preferencesKey } from './usePreferences'

/** Removes the choices of a subject; the cache then shows "no preference" (same session rule). */
export function useRemovePreferences(userId: string, subjectId: string) {
  const queryClient = useQueryClient()
  return useMutation<void, Error, void, { token: string | null }>({
    onMutate: () => ({ token: getSnapshot().token }),
    mutationFn: () => preferenceService.remove(subjectId),
    onSuccess: async (_none, _variables, context) => {
      if (context?.token == null || context.token !== getSnapshot().token) {
        return
      }
      await queryClient.cancelQueries({ queryKey: preferencesKey(userId, subjectId) })
      queryClient.setQueryData<PreferencesResponse>(preferencesKey(userId, subjectId), {
        subject_id: subjectId,
        answer_length: null,
        explanation_style: null,
        updated_at: null,
      })
    },
  })
}
