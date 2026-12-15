import { HttpResponse, http } from 'msw'
import type { AttemptDetail, AttemptSummary, ProgressResponse } from '../types/api'
import { API } from './api'
import { SUBJECT } from './materials'
import { server } from './server'
import { DOCUMENT, questions } from './studentPractice'

export const HISTORY_PAGE = `/subjects/${SUBJECT.id}/practice-history`
const BASE = `${API}/subjects/${SUBJECT.id}`

export function attempt(number: number, correct: number): AttemptSummary {
  return {
    id: `00000000-0000-4000-8000-00000000f00${number}`,
    document_id: DOCUMENT,
    filename: 'apunte.pdf',
    created_at: `2026-12-1${number}T10:00:00Z`,
    answered: 2,
    correct,
    percent: correct * 50,
  }
}

export function detail(number: number, results: boolean[]): AttemptDetail {
  return {
    ...attempt(number, results.filter(Boolean).length),
    answers: results.map((is_correct, index) => ({
      question_id: questions[index]!.id,
      revision: 1,
      selected_option: is_correct ? 0 : 1,
      is_correct,
      topic: questions[index]!.topic,
      question:
        index === 0
          ? {
              text: questions[0]!.text,
              options: questions[0]!.options,
              correct_option: 0,
              explanation: questions[0]!.explanation,
            }
          : null,
    })),
  }
}

export const progress: ProgressResponse = {
  attempts: 2,
  subject: { answered: 4, correct: 1, percent: 25 },
  topics: [
    {
      document_id: DOCUMENT,
      filename: 'apunte.pdf',
      title: 'Claves',
      answered: 3,
      correct: 1,
      percent: 33,
      suggestion: 'reinforce',
      few: false,
    },
    {
      document_id: DOCUMENT,
      filename: 'apunte.pdf',
      title: null,
      answered: 1,
      correct: 0,
      percent: 0,
      suggestion: 'look',
      few: true,
    },
  ],
}

export function serveHistory(items = [attempt(2, 2), attempt(1, 0)], total = items.length) {
  const state = { requests: [] as string[] }
  const details = [detail(1, [false, false]), detail(2, [true, true])]
  const record = (request: Request) => {
    state.requests.push(`${request.method} ${new URL(request.url).pathname}`)
  }
  server.use(
    http.get(`${BASE}/practice-history`, ({ request }) => {
      record(request)
      return HttpResponse.json({ items, total })
    }),
    http.get(`${BASE}/practice-progress`, ({ request }) => {
      record(request)
      return HttpResponse.json(
        total === 0
          ? { attempts: 0, subject: { answered: 0, correct: 0, percent: null }, topics: [] }
          : progress,
      )
    }),
    http.get(`${BASE}/practice-history/:id`, ({ request, params }) => {
      record(request)
      return HttpResponse.json(details.find((item) => item.id === params['id']) ?? details[0]!)
    }),
    http.delete(`${BASE}/practice-history`, ({ request }) => {
      record(request)
      return new HttpResponse(null, { status: 204 })
    }),
    http.delete(`${BASE}/practice-history/:id`, ({ request }) => {
      record(request)
      return new HttpResponse(null, { status: 204 })
    }),
    http.delete(`${API}/users/me/practice-history`, ({ request }) => {
      record(request)
      return new HttpResponse(null, { status: 204 })
    }),
  )
  return state
}

export interface SavedBody {
  attempt_key: string
  answers: { question_id: string; revision: number; selected_option: number }[]
}

/** The save route: `replies` are used in order, the last one repeats. */
export function serveSave(
  replies: { status: number; code?: string; skipped?: number; removed?: boolean }[] = [
    { status: 201 },
  ],
) {
  const bodies: SavedBody[] = []
  server.use(
    http.get(`${BASE}/practice-history`, () => HttpResponse.json({ items: [], total: 0 })),
    http.post(`${BASE}/practice/${DOCUMENT}/attempts`, async ({ request }) => {
      bodies.push((await request.json()) as SavedBody)
      const reply = replies[Math.min(bodies.length, replies.length) - 1]!
      if (reply.status >= 400) {
        return HttpResponse.json(
          { code: reply.code ?? 'CONFLICT', message: 'server text' },
          { status: reply.status },
        )
      }
      return HttpResponse.json(
        {
          attempt: attempt(1, 1),
          skipped: reply.skipped ?? 0,
          removed_oldest: reply.removed ?? false,
        },
        { status: reply.status },
      )
    }),
  )
  return bodies
}
