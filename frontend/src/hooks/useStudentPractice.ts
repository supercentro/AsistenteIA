import { useQuery } from '@tanstack/react-query'
import { studentPracticeService } from '../services/studentPracticeService'

/**
 * Read once per visit and dropped on leaving (`gcTime: 0`): the next visit sees what is published
 * then, and the questions never change under a student who is practising.
 */
const ONCE_PER_VISIT = {
  retry: false,
  gcTime: 0,
  staleTime: Infinity,
  refetchOnWindowFocus: false,
  refetchOnReconnect: false,
} as const

export function usePracticeDocuments(userId: string, subjectId: string) {
  return useQuery({
    ...ONCE_PER_VISIT,
    queryKey: ['student-practice', userId, subjectId],
    queryFn: () => studentPracticeService.documents(subjectId),
  })
}

export function usePracticeQuestions(userId: string, subjectId: string, documentId: string) {
  return useQuery({
    ...ONCE_PER_VISIT,
    queryKey: ['student-practice', userId, subjectId, documentId],
    queryFn: () => studentPracticeService.questions(subjectId, documentId),
  })
}
