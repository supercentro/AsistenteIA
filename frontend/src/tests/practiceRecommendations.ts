import { HttpResponse, http } from 'msw'
import type { RecommendationsResponse } from '../types/api'
import { API } from './api'
import { SUBJECT } from './materials'
import { server } from './server'
import { DOCUMENT } from './studentPractice'

const PATH = `${API}/subjects/${SUBJECT.id}/practice-recommendations`
export const OTHER_DOCUMENT = '00000000-0000-4000-8000-0000000000d2'

export const recommendations: RecommendationsResponse = {
  attempts: 3,
  total: 4,
  items: [
    {
      kind: 'reinforce',
      document_id: DOCUMENT,
      filename: 'apunte.pdf',
      title: 'Claves',
      answered: 3,
      correct: 1,
      published: null,
      few: false,
    },
    {
      kind: 'look',
      document_id: DOCUMENT,
      filename: 'apunte.pdf',
      title: null,
      answered: 1,
      correct: 0,
      published: null,
      few: true,
    },
    {
      kind: 'continue',
      document_id: DOCUMENT,
      filename: 'apunte.pdf',
      title: null,
      answered: 4,
      correct: null,
      published: 10,
      few: false,
    },
    {
      kind: 'start',
      document_id: OTHER_DOCUMENT,
      filename: 'guia.pdf',
      title: null,
      answered: 0,
      correct: null,
      published: 6,
      few: false,
    },
  ],
}

/** The route of the suggestions: every request is recorded; `reply` can be a failure. */
export function serveRecommendations(
  reply: RecommendationsResponse | (() => Response) = recommendations,
) {
  const state = { requests: [] as string[] }
  server.use(
    http.get(PATH, ({ request }) => {
      state.requests.push(`${request.method} ${new URL(request.url).pathname}`)
      return typeof reply === 'function' ? reply() : HttpResponse.json(reply)
    }),
  )
  return state
}
