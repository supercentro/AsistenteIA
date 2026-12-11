import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { llmUsageService, type UsageFilters } from '../services/llmUsageService'
import type { LlmUsageResponse } from '../types/api'

/** Read when the screen opens or the filters change, and not kept after leaving it. */
export function useLlmUsage(userId: string, filters: UsageFilters) {
  return useQuery<LlmUsageResponse>({
    queryKey: ['llm-usage', userId, filters],
    queryFn: () => llmUsageService.get(filters),
    placeholderData: keepPreviousData,
    retry: false,
    gcTime: 0,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  })
}
