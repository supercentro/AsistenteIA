import { HttpResponse, http } from 'msw'
import { beforeEach, describe, expect, it } from 'vitest'
import { startSession } from '../lib/session'
import { API, TOKEN_VALUE } from '../tests/api'
import { comparison, DEEPEVAL_ID, LATER_ID, runDetail, runList } from '../tests/quality'
import { server } from '../tests/server'
import { ragQualityService } from './ragQualityService'

const BASE = `${API}/admin/rag-quality`

function serve(path: string, body: object): { method: string; url: string }[] {
  const seen: { method: string; url: string }[] = []
  server.use(
    http.all(`${BASE}${path}`, ({ request }) => {
      seen.push({ method: request.method, url: request.url })
      return HttpResponse.json(body)
    }),
  )
  return seen
}

describe('ragQualityService', () => {
  beforeEach(() => {
    startSession(TOKEN_VALUE, 3600)
  })

  it('lists the runs with one read and no query parameter', async () => {
    const seen = serve('/runs', runList())

    await expect(ragQualityService.list()).resolves.toEqual(runList())

    expect(seen).toEqual([{ method: 'GET', url: `${BASE}/runs` }])
  })

  it('reads a run with its identifier encoded in the path', async () => {
    const seen = serve('/runs/a%2Fb', runDetail())

    await expect(ragQualityService.get('a/b')).resolves.toEqual(runDetail())

    expect(seen).toEqual([{ method: 'GET', url: `${BASE}/runs/a%2Fb` }])
  })

  it('compares with both identifiers as query parameters', async () => {
    const seen = serve('/comparison', comparison())

    await expect(ragQualityService.compare(DEEPEVAL_ID, LATER_ID)).resolves.toEqual(comparison())

    expect(seen).toEqual([
      { method: 'GET', url: `${BASE}/comparison?baseline=${DEEPEVAL_ID}&run=${LATER_ID}` },
    ])
  })
})
