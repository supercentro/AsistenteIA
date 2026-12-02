import { apiClient } from '../lib/apiClient'

export const accountService = {
  /**
   * Deletes the caller's own account after confirming the current password. The password travels
   * in the JSON body of the `DELETE`; nothing else identifies the account (it is the token's).
   */
  async remove(password: string): Promise<void> {
    await apiClient.delete('/users/me', { data: { password } })
  },
}
