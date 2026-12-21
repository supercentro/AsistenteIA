import { Link } from 'react-router-dom'
import { Card } from '../components/Card'
import { PolicyView } from '../components/PolicyView'
import { ThemeSelect } from '../components/ThemeSelect'
import { useFocusOnMount } from '../hooks/useFocusOnMount'
import { strings } from '../lib/strings.es'
import { STANDALONE_LINK } from '../lib/styles'

/** Public: readable before registering, and by any signed-in user, held or not. */
export default function PrivacyPage() {
  const heading = useFocusOnMount<HTMLHeadingElement>()
  return (
    <main className="mx-auto flex max-w-2xl flex-col gap-4 px-4 py-8">
      <ThemeSelect className="self-end" />
      <h1 ref={heading} tabIndex={-1} className="text-2xl font-semibold">
        {strings.privacy.title}
      </h1>
      <Card className="sm:p-6">
        <PolicyView />
      </Card>
      <Link className={STANDALONE_LINK} to="/">
        {strings.privacy.back}
      </Link>
    </main>
  )
}
