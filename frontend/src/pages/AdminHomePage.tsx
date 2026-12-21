import { Link } from 'react-router-dom'
import { llmUsageDashboardEnabled } from '../lib/features'
import { strings } from '../lib/strings.es'
import { STANDALONE_LINK } from '../lib/styles'

/** Start of an administrator. It requests nothing: it only links to the tools that are on. */
export default function AdminHomePage() {
  return (
    <section className="flex flex-col gap-3">
      <h1 className="text-2xl font-semibold">{strings.admin.title}</h1>
      {llmUsageDashboardEnabled() ? (
        <Link className={`self-start ${STANDALONE_LINK}`} to="/admin/usage">
          {strings.admin.toUsage}
        </Link>
      ) : (
        <p className="text-ink-muted">{strings.admin.empty}</p>
      )}
    </section>
  )
}
