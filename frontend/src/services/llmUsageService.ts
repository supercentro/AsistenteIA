import { apiClient } from '../lib/apiClient'
import type { LlmUsageResponse } from '../types/api'

/** Empty values are not sent: the server applies its own defaults. */
export interface UsageFilters {
  from: string
  to: string
  model: string
}

export const llmUsageService = {
  async get({ from, to, model }: UsageFilters): Promise<LlmUsageResponse> {
    const { data } = await apiClient.get<LlmUsageResponse>('/admin/llm-usage', {
      params: {
        from: from || undefined,
        to: to || undefined,
        model: model || undefined,
      },
    })
    return data
  },
}
