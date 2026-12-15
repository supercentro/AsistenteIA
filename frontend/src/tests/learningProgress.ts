import { HttpResponse, http } from 'msw'
import type { EvolutionResponse, OverviewResponse } from '../types/api'
import { API } from './api'
import { SUBJECT } from './materials'
import { server } from './server'
import { DOCUMENT } from './studentPractice'

export const EVOLUTION_PAGE = `/subjects/${SUBJECT.id}/practice-evolution/${DOCUMENT}`
export const OVERVIEW_PAGE = '/practice-overview'
const EVOLUTION_PATH = `${API}/subjects/${SUBJECT.id}/practice-evolution/${DOCUMENT}`
const OVERVIEW_PATH = `${API}/users/me/practice-overview`

function point(number: number, correct: number, cumulativeCorrect: number, cumulative: number) {
  return {
    attempt_id: `00000000-0000-4000-8000-00000000e00${number}`,
    created_at: `2026-12-1${number}T10:00:00Z`,
    answered: 2,
    correct,
    session_percent: correct * 50,
    cumulative_answered: cumulative,
    cumulative_correct: cumulativeCorrect,
    cumulative_percent: Math.round((cumulativeCorrect * 100) / cumulative),
  }
}

export const threeAttempts: EvolutionResponse = {
  document_id: DOCUMENT,
  filename: 'apunte.pdf',
  points: [point(1, 0, 0, 2), point(2, 1, 1, 4), point(3, 2, 4, 6)],
  change_points: 67,
  coverage: { answered: 4, published: 10 },
}

export const twoAttempts: EvolutionResponse = {
  ...threeAttempts,
  points: threeAttempts.points.slice(0, 2),
  change_points: null,
}

export const noAttempts: EvolutionResponse = {
  ...threeAttempts,
  points: [],
  change_points: null,
  coverage: { answered: 0, published: 0 },
}

export const overviewItems: OverviewResponse['items'] = [
  {
    subject_id: SUBJECT.id,
    subject_name: SUBJECT.name,
    attempts: 3,
    last_practised_at: '2026-12-13T10:00:00Z',
    answered: 6,
    correct: 4,
    percent: 67,
  },
]

/** The two readings: every request is recorded; `evolution` can be replaced per call. */
export function serveProgress(
  evolution: EvolutionResponse | (() => Response) = threeAttempts,
  items = overviewItems,
  total = items.length,
) {
  const state = { requests: [] as string[] }
  const record = (request: Request) => {
    const url = new URL(request.url)
    state.requests.push(`${request.method} ${url.pathname}${url.search}`)
  }
  server.use(
    // The subjects page, where the overview is linked from.
    http.get(`${API}/subjects`, () => HttpResponse.json([SUBJECT])),
    http.get(EVOLUTION_PATH, ({ request }) => {
      record(request)
      return typeof evolution === 'function' ? evolution() : HttpResponse.json(evolution)
    }),
    http.get(OVERVIEW_PATH, ({ request }) => {
      record(request)
      return HttpResponse.json({ items, total })
    }),
  )
  return state
}
