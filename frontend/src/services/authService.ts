import { apiClient } from '../lib/apiClient'
import type {
  LoginRequest,
  LoginResponse,
  MfaVerifyRequest,
  RegisterRequest,
  TokenResponse,
  User,
} from '../types/api'

export const authService = {
  async login(credentials: LoginRequest): Promise<LoginResponse> {
    const { data } = await apiClient.post<LoginResponse>('/auth/login', credentials, {
      public: true,
    })
    return data
  },

  /** Second step of an administrator's sign-in: the challenge and the one-time code. */
  async verifyMfa(payload: MfaVerifyRequest): Promise<TokenResponse> {
    const { data } = await apiClient.post<TokenResponse>('/auth/mfa/verify', payload, {
      public: true,
    })
    return data
  },

  /**
   * Revoke every token of the account. Any answer (also 401 or 500) resolves: the caller ends the
   * session either way, and a refusal here must not be reported as an expired session.
   */
  async logout(): Promise<void> {
    await apiClient.post('/auth/logout', undefined, { validateStatus: () => true })
  },

  async register(payload: RegisterRequest): Promise<User> {
    const { data } = await apiClient.post<User>('/auth/register', payload, { public: true })
    return data
  },

  async me(): Promise<User> {
    const { data } = await apiClient.get<User>('/users/me')
    return data
  },
}
