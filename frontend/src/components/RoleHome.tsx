import { Navigate } from 'react-router-dom'
import { useSession } from '../hooks/useSession'
import { homeFor } from '../lib/home'

/** The start route of a signed-in user, by role. */
export function RoleHome() {
  const { user } = useSession()
  return <Navigate to={homeFor(user?.role)} replace />
}
