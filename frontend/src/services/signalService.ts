import { apiClient } from '../lib/apiClient'
import type { LearningSignalsResponse } from '../types/api'

export const signalService = {
  /** One request: the route takes no parameter. */
  async list(subjectId: string): Promise<LearningSignalsResponse> {
    const { data } = await apiClient.get<LearningSignalsResponse>(
      `/subjects/${encodeURIComponent(subjectId)}/activity/signals`,
    )
    return data
  },
}
