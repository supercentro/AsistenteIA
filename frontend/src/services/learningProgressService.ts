import { apiClient } from '../lib/apiClient'
import type { EvolutionResponse, OverviewResponse } from '../types/api'

/** Subjects per page of the overview. */
export const OVERVIEW_PAGE_SIZE = 20

/** Reads only: the figures are derived on the server from the practice the student saved. */
export const learningProgressService = {
  async evolution(subjectId: string, documentId: string): Promise<EvolutionResponse> {
    const { data } = await apiClient.get<EvolutionResponse>(
      `/subjects/${encodeURIComponent(subjectId)}/practice-evolution/${encodeURIComponent(documentId)}`,
    )
    return data
  },

  async overview(offset: number): Promise<OverviewResponse> {
    const { data } = await apiClient.get<OverviewResponse>('/users/me/practice-overview', {
      params: { limit: OVERVIEW_PAGE_SIZE, offset },
    })
    return data
  },
}
