import { Link } from 'react-router-dom'
import { ThemeSelect } from '../components/ThemeSelect'
import { strings } from '../lib/strings.es'
import { STANDALONE_LINK } from '../lib/styles'

export default function NotFoundPage() {
  return (
    <main className="mx-auto flex min-h-screen max-w-2xl flex-col items-center justify-center gap-4 p-6 text-center">
      <h1 className="text-2xl font-semibold">{strings.notFound.title}</h1>
      <Link className={STANDALONE_LINK} to="/">
        {strings.notFound.backHome}
      </Link>
      <ThemeSelect />
    </main>
  )
}
