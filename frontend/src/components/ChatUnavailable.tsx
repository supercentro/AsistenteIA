import { Link } from 'react-router-dom'
import { useSubjectUnavailable } from '../hooks/useSubjectUnavailable'
import { strings } from '../lib/strings.es'
import { STANDALONE_LINK } from '../lib/styles'

/** The subject does not exist for this account: the same view whichever the cause. */
export function ChatUnavailable() {
  useSubjectUnavailable()
  return (
    <section className="flex flex-col items-start gap-3">
      <h1 className="text-2xl font-semibold">{strings.chat.unavailable.title}</h1>
      <p className="text-ink-muted">{strings.chat.unavailable.body}</p>
      <Link className={STANDALONE_LINK} to="/subjects">
        {strings.chat.back}
      </Link>
    </section>
  )
}
