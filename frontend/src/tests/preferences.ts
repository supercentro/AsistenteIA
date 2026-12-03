import { HttpResponse, http } from 'msw'
import type { PreferencesResponse } from '../types/api'
import { API } from './api'
import { server } from './server'

export const PREFERENCES_SWITCH = 'VITE_STUDENT_PREFERENCES_ENABLED'

export interface PreferencesState {
  stored: Pick<PreferencesResponse, 'answer_length' | 'explanation_style'>
  reads: number
  /** The bodies of every replace, in order. */
  writes: unknown[]
  deletions: number
  allDeletions: number
  /** Decides the answer of the replace; the default behaves like the backend on success. */
  replace: (body: Record<string, unknown>, state: PreferencesState) => Response | Promise<Response>
}

export function preferencesOf(
  subjectId: string,
  stored: PreferencesState['stored'],
): PreferencesResponse {
  const empty = stored.answer_length === null && stored.explanation_style === null
  return {
    subject_id: subjectId,
    ...stored,
    updated_at: empty ? null : '2026-12-03T10:00:00Z',
  }
}

/** Serves the preference routes of one subject; the state can be changed by the test. */
export function servePreferences(
  subjectId: string,
  initial: Partial<PreferencesState['stored']> = {},
): PreferencesState {
  const state: PreferencesState = {
    stored: { answer_length: null, explanation_style: null, ...initial },
    reads: 0,
    writes: [],
    deletions: 0,
    allDeletions: 0,
    replace: (body, current) => {
      current.stored = {
        answer_length: (body.answer_length as PreferencesState['stored']['answer_length']) ?? null,
        explanation_style:
          (body.explanation_style as PreferencesState['stored']['explanation_style']) ?? null,
      }
      return HttpResponse.json(preferencesOf(subjectId, current.stored))
    },
  }
  const path = `${API}/subjects/${subjectId}/preferences`
  server.use(
    http.get(path, () => {
      state.reads += 1
      return HttpResponse.json(preferencesOf(subjectId, state.stored))
    }),
    http.put(path, async ({ request }) => {
      const body = (await request.json()) as Record<string, unknown>
      state.writes.push(body)
      return state.replace(body, state)
    }),
    http.delete(path, () => {
      state.deletions += 1
      state.stored = { answer_length: null, explanation_style: null }
      return new HttpResponse(null, { status: 204 })
    }),
    http.delete(`${API}/users/me/preferences`, () => {
      state.allDeletions += 1
      state.stored = { answer_length: null, explanation_style: null }
      return new HttpResponse(null, { status: 204 })
    }),
  )
  return state
}
