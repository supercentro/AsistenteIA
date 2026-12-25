import { useQuery } from '@tanstack/react-query'
import { ragQualityService } from '../services/ragQualityService'

/** Read when the screen needs it and not kept after leaving it. */
const OPTIONS = {
  retry: false,
  gcTime: 0,
  refetchOnWindowFocus: false,
  refetchOnReconnect: false,
} as const

export function useQualityRuns(userId: string) {
  return useQuery({
    queryKey: ['rag-quality', userId, 'runs'],
    queryFn: () => ragQualityService.list(),
    ...OPTIONS,
  })
}

export function useQualityRun(userId: string, runId: string) {
  return useQuery({
    queryKey: ['rag-quality', userId, 'run', runId],
    queryFn: () => ragQualityService.get(runId),
    ...OPTIONS,
  })
}

export function useQualityComparison(userId: string, baseline: string, run: string) {
  return useQuery({
    queryKey: ['rag-quality', userId, 'comparison', baseline, run],
    queryFn: () => ragQualityService.compare(baseline, run),
    enabled: baseline !== run,
    ...OPTIONS,
  })
}
