import { useQuery } from '@tanstack/react-query'
import { signalService } from '../services/signalService'
import { topicService } from '../services/topicService'
import type { LearningSignalsResponse, TopicRankingResponse } from '../types/api'

/*
 * The two reads of the recommendations view. Their keys are its own: sharing them with the ranking
 * or the signals view would let one view show what was read for the other. Read once per visit and
 * never kept, like those views.
 */
const ONCE_PER_VISIT = {
  retry: false,
  staleTime: Infinity,
  gcTime: 0,
  refetchOnWindowFocus: false,
  refetchOnReconnect: false,
  refetchOnMount: false,
  refetchInterval: false,
} as const

export function useRecommendationSources(userId: string, subjectId: string) {
  const ranking = useQuery<TopicRankingResponse>({
    queryKey: ['recommendations', 'ranking', userId, subjectId],
    queryFn: () => topicService.ranking(subjectId),
    ...ONCE_PER_VISIT,
  })
  const signals = useQuery<LearningSignalsResponse>({
    queryKey: ['recommendations', 'signals', userId, subjectId],
    queryFn: () => signalService.list(subjectId),
    ...ONCE_PER_VISIT,
  })
  return {
    ranking,
    signals,
    /**
     * While either has no answer yet (also when paused without a connection) or is being read
     * again: a new response is never paired with an old one.
     */
    isReading: ranking.isPending || signals.isPending || ranking.isFetching || signals.isFetching,
    /** Both, always: the two have to describe the same moment. */
    readAgain: () => {
      void ranking.refetch()
      void signals.refetch()
    },
  }
}
