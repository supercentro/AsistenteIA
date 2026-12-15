import { apiClient } from '../lib/apiClient'
import type { StudentPracticeDocumentList, StudentPracticeQuestionList } from '../types/api'

function practicePath(subjectId: string): string {
  return `/subjects/${encodeURIComponent(subjectId)}/practice`
}

/** Two reads. There is nothing to send: the answers stay in the page. */
export const studentPracticeService = {
  async documents(subjectId: string): Promise<StudentPracticeDocumentList> {
    const { data } = await apiClient.get<StudentPracticeDocumentList>(practicePath(subjectId))
    return data
  },

  async questions(subjectId: string, documentId: string): Promise<StudentPracticeQuestionList> {
    const { data } = await apiClient.get<StudentPracticeQuestionList>(
      `${practicePath(subjectId)}/${encodeURIComponent(documentId)}`,
    )
    return data
  },
}
