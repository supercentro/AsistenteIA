import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { practiceHistoryService } from '../services/practiceHistoryService'
import type { AttemptSubmission } from '../types/api'

const key = (userId: string, ...rest: (string | number)[]) => ['practice-history', userId, ...rest]

/** Results of one person: not kept after leaving the page. */
const PRIVATE = { retry: false, gcTime: 0 } as const

export function useAttempts(userId: string, subjectId: string, offset: number) {
  return useQuery({
    ...PRIVATE,
    queryKey: key(userId, subjectId, 'list', offset),
    queryFn: () => practiceHistoryService.list(subjectId, offset),
    // The page stays, with its focus, while the next one is read.
    placeholderData: keepPreviousData,
  })
}

/** Kept attempts of one document, to warn before the oldest one is removed. */
export function useDocumentAttemptCount(userId: string, subjectId: string, documentId: string) {
  return useQuery({
    ...PRIVATE,
    queryKey: key(userId, subjectId, 'count', documentId),
    queryFn: () => practiceHistoryService.countForDocument(subjectId, documentId),
  })
}

export function useProgress(userId: string, subjectId: string) {
  return useQuery({
    ...PRIVATE,
    queryKey: key(userId, subjectId, 'progress'),
    queryFn: () => practiceHistoryService.progress(subjectId),
  })
}

export function useAttempt(userId: string, subjectId: string, attemptId: string | undefined) {
  return useQuery({
    ...PRIVATE,
    queryKey: key(userId, subjectId, 'attempt', attemptId ?? ''),
    queryFn: () => practiceHistoryService.detail(subjectId, attemptId ?? ''),
    enabled: attemptId !== undefined,
  })
}

export function useSavePractice(userId: string, subjectId: string, documentId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    gcTime: 0,
    mutationFn: (body: AttemptSubmission) =>
      practiceHistoryService.save(subjectId, documentId, body),
    onSuccess: () => queryClient.removeQueries({ queryKey: key(userId, subjectId) }),
  })
}

export type Removal =
  { kind: 'attempt'; subjectId: string; attemptId: string } | { kind: 'subject'; subjectId: string }

export function useRemovePractice(userId: string) {
  const queryClient = useQueryClient()
  return useMutation<void, Error, Removal>({
    gcTime: 0,
    mutationFn: (removal) =>
      removal.kind === 'attempt'
        ? practiceHistoryService.remove(removal.subjectId, removal.attemptId)
        : practiceHistoryService.removeSubject(removal.subjectId),
    // Also after a failure: the server may have deleted before the answer was lost.
    onSettled: () => queryClient.invalidateQueries({ queryKey: key(userId) }),
  })
}

export function useRemoveAllPractice(userId: string) {
  const queryClient = useQueryClient()
  return useMutation<void, Error, void>({
    gcTime: 0,
    mutationFn: () => practiceHistoryService.removeAll(),
    onSuccess: () => queryClient.removeQueries({ queryKey: key(userId) }),
  })
}
