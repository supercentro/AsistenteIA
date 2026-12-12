import { useMutation } from '@tanstack/react-query'
import { clearNotice, endSession, setUser, startSession } from '../lib/session'
import { authService } from '../services/authService'
import type {
  LoginRequest,
  MfaChallengeResponse,
  MfaVerifyRequest,
  TokenResponse,
  User,
} from '../types/api'

/** The credentials were accepted but the session could not be completed (profile or lifetime). */
export class LoginIncompleteError extends Error {
  constructor() {
    super('Login could not be completed')
    this.name = 'LoginIncompleteError'
  }
}

/** What a first step can end in: a session, or (administrators) a challenge for the code. */
export type LoginOutcome =
  { kind: 'session'; user: User } | { kind: 'challenge'; challenge: string; expiresIn: number }

function isChallenge(
  response: TokenResponse | MfaChallengeResponse,
): response is MfaChallengeResponse {
  return 'mfa_required' in response
}

/** The token is the session only once the profile is read; otherwise nothing is left behind. */
async function establishSession(token: TokenResponse): Promise<User> {
  try {
    startSession(token.access_token, token.expires_in)
  } catch {
    throw new LoginIncompleteError()
  }
  try {
    const user = await authService.me()
    setUser(user)
    return user
  } catch {
    endSession('login-failed')
    clearNotice()
    throw new LoginIncompleteError()
  }
}

/** Login, then the profile; the session counts as established only when both succeed. */
export function useLogin() {
  return useMutation<LoginOutcome, Error, LoginRequest>({
    mutationFn: async (credentials) => {
      const response = await authService.login(credentials)
      if (isChallenge(response)) {
        // Not a session: the challenge lives only in the component that asks for the code.
        return { kind: 'challenge', challenge: response.challenge, expiresIn: response.expires_in }
      }
      return { kind: 'session', user: await establishSession(response) }
    },
  })
}

/** Second step: the challenge and the code give the token; then the profile, as in the first. */
export function useVerifyMfa() {
  return useMutation<User, Error, MfaVerifyRequest>({
    mutationFn: async (payload) => establishSession(await authService.verifyMfa(payload)),
  })
}
