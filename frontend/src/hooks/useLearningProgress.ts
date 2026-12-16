import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { learningProgressService } from '../services/learningProgressService'

const key = (userId: string, ...rest: (string | number)[]) => ['learning-progress', userId, ...rest]

/** Results of one person: not kept after leaving the page, and never shown again as current. */
const PRIVATE = { retry: false, gcTime: 0 } as const

export function useEvolution(userId: string, subjectId: string, documentId: string) {
  return useQuery({
    ...PRIVATE,
    queryKey: key(userId, subjectId, documentId),
    queryFn: () => learningProgressService.evolution(subjectId, documentId),
  })
}

export function useOverview(userId: string, offset: number) {
  return useQuery({
    ...PRIVATE,
    queryKey: key(userId, 'overview', offset),
    queryFn: () => learningProgressService.overview(offset),
    // The page stays, with its focus, while the next one is read.
    placeholderData: keepPreviousData,
  })
}
