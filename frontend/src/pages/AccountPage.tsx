import { PageHeader } from '../components/PageHeader'
import { ConsentSection } from '../components/ConsentSection'
import { DeleteAccountSection } from '../components/DeleteAccountSection'
import { HistorySection } from '../components/HistorySection'
import { PreferencesSection } from '../components/PreferencesSection'
import { SavedPracticeSection } from '../components/SavedPracticeSection'
import { useFocusOnMount } from '../hooks/useFocusOnMount'
import { useSession } from '../hooks/useSession'
import { strings } from '../lib/strings.es'

/**
 * The one place to withdraw the consent or delete data. Reachable by any signed-in person, also by
 * a student held at the consent screen; it shows no subject and no conversation content.
 */
export default function AccountPage() {
  const { user } = useSession()
  const heading = useFocusOnMount<HTMLHeadingElement>()

  if (!user) {
    return null
  }

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title={strings.account.title} headingRef={heading} />
      <div className="grid grid-cols-1 items-start gap-4 xl:grid-cols-2">
        <ConsentSection user={user} />
        {user.role === 'student' ? <HistorySection userId={user.id} /> : null}
        {user.role === 'student' ? <PreferencesSection userId={user.id} /> : null}
        {user.role === 'student' ? <SavedPracticeSection userId={user.id} /> : null}
        <DeleteAccountSection user={user} />
      </div>
    </div>
  )
}
