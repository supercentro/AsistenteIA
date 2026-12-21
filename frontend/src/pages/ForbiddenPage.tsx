import { Link } from 'react-router-dom'
import { useSubjectUnavailable } from '../hooks/useSubjectUnavailable'
import { strings } from '../lib/strings.es'
import { STANDALONE_LINK } from '../lib/styles'

export default function ForbiddenPage() {
  useSubjectUnavailable()
  return (
    <section className="mx-auto flex max-w-2xl flex-col items-center justify-center gap-4 p-6 text-center">
      <h1 className="text-2xl font-semibold">{strings.forbidden.title}</h1>
      <p className="text-ink-muted">{strings.forbidden.body}</p>
      <Link className={STANDALONE_LINK} to="/">
        {strings.forbidden.backHome}
      </Link>
    </section>
  )
}
