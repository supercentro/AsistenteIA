import { HttpResponse, http } from 'msw'
import type { LearningSignalsResponse } from '../types/api'
import { API } from './api'
import { SUBJECT } from './materials'
import { server } from './server'

export const SIGNALS_PAGE = `/subjects/${SUBJECT.id}/activity/signals`
const SIGNALS_API = `${API}/subjects/${SUBJECT.id}/activity/signals`

type Signal = LearningSignalsResponse['topics'][number]

export function signal(overrides: Partial<Signal> = {}): Signal {
  return {
    topic_id: '00000000-0000-4000-8000-000000000001',
    title: 'Modelo relacional',
    document_id: '00000000-0000-4000-8000-00000000d0c1',
    filename: 'unidad-1.pdf',
    start_page: 1,
    end_page: 4,
    counted_since: '2026-01-05',
    students_asked: 13,
    students_with_signal: 6,
    ...overrides,
  }
}

export function signals(overrides: Partial<LearningSignalsResponse> = {}): LearningSignalsResponse {
  return {
    window: { start: '2026-01-05', end: '2026-03-29', granularity: 'week', weeks: 12 },
    minimum_group: 5,
    inheritance_gap_minutes: 30,
    catalogue_version: 'v2-draft',
    topics_defined: 3,
    topics: [
      signal(),
      signal({
        topic_id: '00000000-0000-4000-8000-000000000002',
        title: 'Formas normales',
        filename: 'unidad-2.pdf',
        start_page: 5,
        end_page: 5,
        students_asked: 18,
        students_with_signal: 11,
      }),
    ],
    documents_without_topics: [],
    restarted_documents: [],
    ...overrides,
  }
}

export function serveSignals(body: LearningSignalsResponse = signals()) {
  const state = { calls: 0, urls: [] as string[] }
  server.use(
    http.get(SIGNALS_API, ({ request }) => {
      state.calls += 1
      state.urls.push(request.url)
      return HttpResponse.json(body)
    }),
  )
  return state
}

/** Fails the first `times` reads with that status, then answers normally. */
export function failSignals(status: number, times = Number.POSITIVE_INFINITY) {
  const state = { calls: 0 }
  server.use(
    http.get(SIGNALS_API, () => {
      state.calls += 1
      if (state.calls > times) return HttpResponse.json(signals())
      return HttpResponse.json({ code: 'SOMETHING', message: 'server text' }, { status })
    }),
  )
  return state
}
