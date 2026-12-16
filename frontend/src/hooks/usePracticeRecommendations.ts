import { useQuery } from '@tanstack/react-query'
import { practiceRecommendationsService } from '../services/practiceRecommendationsService'

/** Results of one person: not kept after leaving the page, and never shown again as current. */
export function usePracticeRecommendations(userId: string, subjectId: string) {
  return useQuery({
    retry: false,
    gcTime: 0,
    // Under the key of the saved practice, so that deleting it also refreshes this list.
    queryKey: ['practice-history', userId, 'recommendations', subjectId],
    queryFn: () => practiceRecommendationsService.read(subjectId),
  })
}
