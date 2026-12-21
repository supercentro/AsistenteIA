import { Link } from 'react-router-dom'
import { useSubjectUnavailable } from '../hooks/useSubjectUnavailable'
import { strings } from '../lib/strings.es'
import { STANDALONE_LINK } from '../lib/styles'

/**
 * The subject or its material does not exist for this account: the same view whether it exists or
 * not, for another teacher's material and for a capability that is switched off.
 */
export function SubjectNotFound() {
  useSubjectUnavailable()
  return (
    <section className="flex flex-col items-start gap-3">
      <h1 className="text-2xl font-semibold">{strings.materials.notFound.title}</h1>
      <p className="text-ink-muted">{strings.materials.notFound.body}</p>
      <Link className={STANDALONE_LINK} to="/subjects">
        {strings.materials.back}
      </Link>
    </section>
  )
}
