import { apiClient } from '../lib/apiClient'
import type { QualityComparison, QualityRunDetail, QualityRunList } from '../types/api'

/** Read only: the stored evaluation results (change `ai-quality-dashboard`). */
export const ragQualityService = {
  async list(): Promise<QualityRunList> {
    const { data } = await apiClient.get<QualityRunList>('/admin/rag-quality/runs')
    return data
  },
  async get(runId: string): Promise<QualityRunDetail> {
    const { data } = await apiClient.get<QualityRunDetail>(
      `/admin/rag-quality/runs/${encodeURIComponent(runId)}`,
    )
    return data
  },
  async compare(baseline: string, run: string): Promise<QualityComparison> {
    const { data } = await apiClient.get<QualityComparison>('/admin/rag-quality/comparison', {
      params: { baseline, run },
    })
    return data
  },
}
