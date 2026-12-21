import { PageHeader } from '../components/PageHeader'
import { Link } from 'react-router-dom'
import { llmUsageDashboardEnabled } from '../lib/features'
import { strings } from '../lib/strings.es'
import { PANEL, STANDALONE_LINK } from '../lib/styles'

/** Start of an administrator. It requests nothing: it only links to the tools that are on. */
export default function AdminHomePage() {
  return (
    <section className="flex flex-col gap-4">
      <PageHeader title={strings.admin.title} />
      <div className={`${PANEL} max-w-2xl`}>
        {llmUsageDashboardEnabled() ? (
          <Link className={STANDALONE_LINK} to="/admin/usage">
            {strings.admin.toUsage}
          </Link>
        ) : (
          <p className="text-ink-muted">{strings.admin.empty}</p>
        )}
      </div>
    </section>
  )
}
