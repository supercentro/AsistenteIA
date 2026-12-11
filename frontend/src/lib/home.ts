import type { UserRole } from '../types/api'

/**
 * Where a signed-in user starts. An administrator has no subjects and no account page; anyone
 * else, an unknown session included, starts at the subject list.
 */
export function homeFor(role: UserRole | undefined): string {
  return role === 'admin' ? '/admin' : '/subjects'
}
