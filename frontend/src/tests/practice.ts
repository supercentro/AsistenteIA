import { HttpResponse, http } from 'msw'
import type {
  PracticeGenerationRequest,
  PracticeQuestion,
  PracticeQuestionEdit,
  PracticeQuestionList,
} from '../types/api'
import { API } from './api'
import { SUBJECT } from './materials'
import { server } from './server'

export const PRACTICE_DOCUMENT = '00000000-0000-4000-8000-00000000d0c1'
export const PRACTICE_PAGE = `/subjects/${SUBJECT.id}/documents/${PRACTICE_DOCUMENT}/practice`
const BASE = `${API}/subjects/${SUBJECT.id}`
const BANK = `${BASE}/documents/${PRACTICE_DOCUMENT}/practice-questions`

export function question(overrides: Partial<PracticeQuestion> = {}): PracticeQuestion {
  return {
    id: '00000000-0000-4000-8000-0000000000a1',
    document_id: PRACTICE_DOCUMENT,
    state: 'draft',
    text: '¿Qué es una clave primaria?',
    options: ['Identifica cada fila', 'Ordena la tabla', 'Cifra los datos', 'Borra filas'],
    correct_option: 0,
    explanation: 'Identifica de forma única cada fila.',
    revision: 1,
    topic: null,
    sources: [{ page_number: 3, snippet: 'La clave primaria identifica cada fila.' }],
    created_at: '2026-12-13T10:00:00Z',
    updated_at: '2026-12-13T10:00:00Z',
    ...overrides,
  }
}

type Failure = { status: number; code: string; reason?: string }

const failure = ({ status, code, reason }: Failure) =>
  HttpResponse.json(
    { code, message: 'server text', ...(reason ? { details: { reason } } : {}) },
    { status },
  )

/** A small bank in memory; `fail` makes the next write answer with that error. */
export function serveBank(initial: Partial<PracticeQuestionList> = {}) {
  const state = {
    bank: { items: [], topics: [], ...initial } as PracticeQuestionList,
    generations: [] as PracticeGenerationRequest[],
    edits: [] as PracticeQuestionEdit[],
    deletions: [] as string[],
    fail: null as Failure | null,
    discarded: 0,
    duplicates: 0,
    /** A promise the next generation waits for. */
    hold: null as Promise<void> | null,
  }
  const change = (id: string, patch: Partial<PracticeQuestion>) => {
    const current = state.bank.items.find((item) => item.id === id) as PracticeQuestion
    const next = { ...current, ...patch, revision: current.revision + 1 }
    state.bank = {
      ...state.bank,
      items: state.bank.items.map((item) => (item.id === id ? next : item)),
    }
    return HttpResponse.json(next)
  }
  server.use(
    http.get(`${BASE}/documents`, () => HttpResponse.json([])),
    http.get(BANK, () => HttpResponse.json(state.bank)),
    http.post(BANK, async ({ request }) => {
      state.generations.push((await request.json()) as PracticeGenerationRequest)
      if (state.fail) return failure(state.fail)
      const created = question()
      state.bank = { ...state.bank, items: [...state.bank.items, created] }
      if (state.hold) await state.hold
      const { discarded, duplicates } = state
      return HttpResponse.json({ items: [created], discarded, duplicates }, { status: 201 })
    }),
    http.put(`${BASE}/practice-questions/:id`, async ({ request, params }) => {
      const body = (await request.json()) as PracticeQuestionEdit
      state.edits.push(body)
      if (state.fail) return failure(state.fail)
      return change(params.id as string, { ...body, state: 'draft' })
    }),
    http.post(`${BASE}/practice-questions/:id/publish`, ({ params }) =>
      state.fail ? failure(state.fail) : change(params.id as string, { state: 'published' }),
    ),
    http.post(`${BASE}/practice-questions/:id/unpublish`, ({ params }) =>
      state.fail ? failure(state.fail) : change(params.id as string, { state: 'draft' }),
    ),
    http.delete(`${BASE}/practice-questions/:id`, ({ request, params }) => {
      state.deletions.push(new URL(request.url).searchParams.get('revision') ?? '')
      if (state.fail) return failure(state.fail)
      state.bank = {
        ...state.bank,
        items: state.bank.items.filter((item) => item.id !== params.id),
      }
      return new HttpResponse(null, { status: 204 })
    }),
  )
  return state
}
