import { apiClient } from '../lib/apiClient'
import type { RecommendationsResponse } from '../types/api'

/** Reads only: the list is derived on the server from the practice the student saved. */
export const practiceRecommendationsService = {
  async read(subjectId: string): Promise<RecommendationsResponse> {
    const { data } = await apiClient.get<RecommendationsResponse>(
      `/subjects/${encodeURIComponent(subjectId)}/practice-recommendations`,
    )
    return data
  },
}
