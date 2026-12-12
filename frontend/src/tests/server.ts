import { HttpResponse, http } from 'msw'
import { setupServer } from 'msw/node'
import { API } from './api'

/**
 * MSW server shared by all tests. Add request handlers per test with `server.use(...)`.
 * The one default: signing out revokes the token in the backend (change `admin-security`), which
 * most tests do not care about; a test that does overrides it.
 */
export const server = setupServer(
  http.post(`${API}/auth/logout`, () => new HttpResponse(null, { status: 204 })),
)
