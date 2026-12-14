import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { practiceService } from '../services/practiceService'
import type {
  PracticeGenerationRequest,
  PracticeQuestion,
  PracticeQuestionEdit,
  PracticeQuestionList,
} from '../types/api'

interface Ids {
  userId: string
  subjectId: string
  documentId: string
}

const bankKey = ({ userId, subjectId, documentId }: Ids) => [
  'practice-questions',
  userId,
  subjectId,
  documentId,
]

export function usePracticeBank(ids: Ids) {
  return useQuery<PracticeQuestionList>({
    queryKey: bankKey(ids),
    queryFn: () => practiceService.list(ids.subjectId, ids.documentId),
    retry: false,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  })
}

/** Writes on the bank; each one updates the cached list with what the server answered. */
export function usePracticeActions(ids: Ids) {
  const client = useQueryClient()
  const update = (change: (items: PracticeQuestion[]) => PracticeQuestion[]) =>
    client.setQueryData<PracticeQuestionList>(bankKey(ids), (bank) =>
      bank ? { ...bank, items: change(bank.items) } : bank,
    )
  const replace = (changed: PracticeQuestion) =>
    update((items) => items.map((item) => (item.id === changed.id ? changed : item)))

  return {
    generate: useMutation({
      mutationFn: (body: PracticeGenerationRequest) =>
        practiceService.generate(ids.subjectId, ids.documentId, body),
      // The bank may have been read again meanwhile and already hold some of them.
      onSuccess: (data) =>
        update((items) => {
          const known = new Set(items.map((item) => item.id))
          return [...items, ...data.items.filter((item) => !known.has(item.id))]
        }),
      // The server may have stored the drafts although no answer arrived.
      onError: () => client.invalidateQueries({ queryKey: bankKey(ids) }),
    }),
    edit: useMutation({
      mutationFn: ({ id, body }: { id: string; body: PracticeQuestionEdit }) =>
        practiceService.edit(ids.subjectId, id, body),
      onSuccess: replace,
    }),
    setPublished: useMutation({
      mutationFn: ({ question, published }: { question: PracticeQuestion; published: boolean }) =>
        practiceService.setPublished(ids.subjectId, question.id, published, question.revision),
      onSuccess: replace,
    }),
    remove: useMutation({
      mutationFn: (question: PracticeQuestion) =>
        practiceService.remove(ids.subjectId, question.id, question.revision),
      onSuccess: (_, question) => update((items) => items.filter((i) => i.id !== question.id)),
    }),
  }
}
