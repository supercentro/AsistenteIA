import { HttpResponse, http } from 'msw'
import type { StudentPracticeQuestion } from '../types/api'
import { API } from './api'
import { SUBJECT } from './materials'
import { server } from './server'

export const DOCUMENT = '00000000-0000-4000-8000-00000000d0c1'
export const LIST_PAGE = `/subjects/${SUBJECT.id}/practice`
export const RUN_PAGE = `${LIST_PAGE}/${DOCUMENT}`
const BASE = `${API}/subjects/${SUBJECT.id}/practice`

export const questions: StudentPracticeQuestion[] = [
  {
    id: '00000000-0000-4000-8000-0000000000a1',
    text: '¿Qué es una clave primaria?',
    options: ['Identifica cada fila', 'Ordena la tabla', 'Cifra los datos', 'Borra filas'],
    revision: 1,
    correct_option: 0,
    explanation: 'Identifica de forma única cada fila.',
    topic: { title: 'Claves', start_page: 1, end_page: 3 },
    sources: [{ page_number: 3, snippet: 'La clave primaria identifica cada fila.' }],
  },
  {
    id: '00000000-0000-4000-8000-0000000000a2',
    text: '¿Qué hace <b>JOIN</b>?',
    options: ['Combina filas', 'Borra', 'Cifra', 'Ver http://ejemplo.invalid'],
    revision: 1,
    correct_option: 0,
    explanation: 'Combina filas de dos tablas.',
    topic: null,
    sources: [{ page_number: 5, snippet: 'JOIN combina filas.' }],
  },
]

/** The two reads of a student; `requests` holds every request the page made to them. */
export function serveStudentPractice(
  items: StudentPracticeQuestion[] = questions,
  failure: { status: number; code: string } | null = null,
) {
  const state = { requests: [] as string[] }
  const answer = (url: string, body: unknown) => {
    state.requests.push(url)
    if (!failure) return HttpResponse.json(body as Record<string, unknown>)
    return HttpResponse.json(
      { code: failure.code, message: 'server text' },
      { status: failure.status },
    )
  }
  server.use(
    http.get(BASE, ({ request }) =>
      answer(request.url, {
        items: items.length
          ? [{ document_id: DOCUMENT, filename: 'apunte.pdf', question_count: items.length }]
          : [],
      }),
    ),
    http.get(`${BASE}/${DOCUMENT}`, ({ request }) =>
      answer(request.url, { filename: 'apunte.pdf', items }),
    ),
  )
  return state
}
