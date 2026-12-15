import { apiClient } from '../lib/apiClient'
import type {
  AttemptDetail,
  AttemptList,
  AttemptSaved,
  AttemptSubmission,
  ProgressResponse,
} from '../types/api'

/** Attempts per page of the history. */
export const HISTORY_PAGE_SIZE = 20

/** Attempts kept per document; the server enforces it (`MAX_ATTEMPTS_PER_DOCUMENT`). */
export const ATTEMPT_LIMIT = 50

const subjectPath = (subjectId: string) => `/subjects/${encodeURIComponent(subjectId)}`
const historyPath = (subjectId: string) => `${subjectPath(subjectId)}/practice-history`
const attemptPath = (subjectId: string, attemptId: string) =>
  `${historyPath(subjectId)}/${encodeURIComponent(attemptId)}`

/** The only requests that carry or return what a student answered. */
export const practiceHistoryService = {
  async save(
    subjectId: string,
    documentId: string,
    body: AttemptSubmission,
  ): Promise<AttemptSaved> {
    const { data } = await apiClient.post<AttemptSaved>(
      `${subjectPath(subjectId)}/practice/${encodeURIComponent(documentId)}/attempts`,
      body,
    )
    return data
  },

  async list(subjectId: string, offset: number): Promise<AttemptList> {
    const { data } = await apiClient.get<AttemptList>(historyPath(subjectId), {
      params: { limit: HISTORY_PAGE_SIZE, offset },
    })
    return data
  },

  /** How many attempts of one document are kept: only the count is read. */
  async countForDocument(subjectId: string, documentId: string): Promise<number> {
    const { data } = await apiClient.get<AttemptList>(historyPath(subjectId), {
      params: { limit: 1, offset: 0, document_id: documentId },
    })
    return data.total
  },

  async detail(subjectId: string, attemptId: string): Promise<AttemptDetail> {
    const { data } = await apiClient.get<AttemptDetail>(attemptPath(subjectId, attemptId))
    return data
  },

  async progress(subjectId: string): Promise<ProgressResponse> {
    const { data } = await apiClient.get<ProgressResponse>(
      `${subjectPath(subjectId)}/practice-progress`,
    )
    return data
  },

  async remove(subjectId: string, attemptId: string): Promise<void> {
    await apiClient.delete(attemptPath(subjectId, attemptId))
  },

  async removeSubject(subjectId: string): Promise<void> {
    await apiClient.delete(historyPath(subjectId))
  },

  async removeAll(): Promise<void> {
    await apiClient.delete('/users/me/practice-history')
  },
}
