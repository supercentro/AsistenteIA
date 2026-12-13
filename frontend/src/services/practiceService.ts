import { apiClient } from '../lib/apiClient'
import type {
  PracticeGenerationRequest,
  PracticeGenerationResponse,
  PracticeQuestion,
  PracticeQuestionEdit,
  PracticeQuestionList,
} from '../types/api'

/** Longer than the longest total limit the server accepts for a model call (120 s). */
const GENERATION_TIMEOUT_MS = 130_000

function subjectPath(subjectId: string): string {
  return `/subjects/${encodeURIComponent(subjectId)}`
}

function bankPath(subjectId: string, documentId: string): string {
  return `${subjectPath(subjectId)}/documents/${encodeURIComponent(documentId)}/practice-questions`
}

function questionPath(subjectId: string, questionId: string): string {
  return `${subjectPath(subjectId)}/practice-questions/${encodeURIComponent(questionId)}`
}

export const practiceService = {
  async list(subjectId: string, documentId: string): Promise<PracticeQuestionList> {
    const { data } = await apiClient.get<PracticeQuestionList>(bankPath(subjectId, documentId))
    return data
  },

  async generate(
    subjectId: string,
    documentId: string,
    body: PracticeGenerationRequest,
  ): Promise<PracticeGenerationResponse> {
    const { data } = await apiClient.post<PracticeGenerationResponse>(
      bankPath(subjectId, documentId),
      body,
      { timeout: GENERATION_TIMEOUT_MS },
    )
    return data
  },

  async edit(
    subjectId: string,
    questionId: string,
    body: PracticeQuestionEdit,
  ): Promise<PracticeQuestion> {
    const { data } = await apiClient.put<PracticeQuestion>(
      questionPath(subjectId, questionId),
      body,
    )
    return data
  },

  async setPublished(
    subjectId: string,
    questionId: string,
    published: boolean,
    revision: number,
  ): Promise<PracticeQuestion> {
    const action = published ? 'publish' : 'unpublish'
    const { data } = await apiClient.post<PracticeQuestion>(
      `${questionPath(subjectId, questionId)}/${action}`,
      { revision },
    )
    return data
  },

  async remove(subjectId: string, questionId: string, revision: number): Promise<void> {
    await apiClient.delete(questionPath(subjectId, questionId), { params: { revision } })
  },
}
