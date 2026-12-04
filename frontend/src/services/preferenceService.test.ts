import { HttpResponse, http } from 'msw'
import { describe, expect, it } from 'vitest'
import { startSession } from '../lib/session'
import { API, TOKEN_VALUE } from '../tests/api'
import { preferencesOf } from '../tests/preferences'
import { server } from '../tests/server'
import { preferenceService } from './preferenceService'

const SUBJECT = '33333333-3333-4333-8333-333333333333'

describe('preferenceService', () => {
  it('reads, replaces and removes the choices of one subject', async () => {
    startSession(TOKEN_VALUE, 3600)
    const seen: string[] = []
    const stored = { answer_length: 'brief', explanation_style: null } as const
    server.use(
      http.get(`${API}/subjects/${SUBJECT}/preferences`, () => {
        seen.push('GET')
        return HttpResponse.json(preferencesOf(SUBJECT, stored))
      }),
      http.put(`${API}/subjects/${SUBJECT}/preferences`, async ({ request }) => {
        seen.push(`PUT ${JSON.stringify(await request.json())}`)
        return HttpResponse.json(preferencesOf(SUBJECT, stored))
      }),
      http.delete(`${API}/subjects/${SUBJECT}/preferences`, () => {
        seen.push('DELETE')
        return new HttpResponse(null, { status: 204 })
      }),
    )

    expect((await preferenceService.get(SUBJECT)).answer_length).toBe('brief')
    await preferenceService.replace(SUBJECT, { answer_length: 'brief', explanation_style: null })
    await preferenceService.remove(SUBJECT)

    expect(seen).toEqual([
      'GET',
      'PUT {"answer_length":"brief","explanation_style":null}',
      'DELETE',
    ])
  })

  it('removes the choices of every subject with one request', async () => {
    startSession(TOKEN_VALUE, 3600)
    let calls = 0
    server.use(
      http.delete(`${API}/users/me/preferences`, () => {
        calls += 1
        return new HttpResponse(null, { status: 204 })
      }),
    )

    await preferenceService.removeAll()

    expect(calls).toBe(1)
  })

  it('encodes the subject identifier in the path', async () => {
    startSession(TOKEN_VALUE, 3600)
    let url = ''
    server.use(
      http.get(`${API}/subjects/:id/preferences`, ({ request }) => {
        url = request.url
        return HttpResponse.json(
          preferencesOf(SUBJECT, { answer_length: null, explanation_style: null }),
        )
      }),
    )

    await preferenceService.get('a/b?c')

    expect(url).toContain('/subjects/a%2Fb%3Fc/preferences')
  })
})
