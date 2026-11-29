import { useQuery } from '@tanstack/react-query'
import { signalService } from '../services/signalService'
import type { LearningSignalsResponse } from '../types/api'

/** Read once per visit and never kept, like the activity: no earlier response to compare with. */
export function useLearningSignals(userId: string, subjectId: string) {
  return useQuery<LearningSignalsResponse>({
    queryKey: ['learning-signals', userId, subjectId],
    queryFn: () => signalService.list(subjectId),
    retry: false,
    staleTime: Infinity,
    gcTime: 0,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
    refetchOnMount: false,
    refetchInterval: false,
  })
}
