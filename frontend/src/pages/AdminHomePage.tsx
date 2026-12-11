import { Link } from 'react-router-dom'
import { llmUsageDashboardEnabled } from '../lib/features'
import { strings } from '../lib/strings.es'

/** Start of an administrator. It requests nothing: it only links to the tools that are on. */
export default function AdminHomePage() {
  return (
    <section className="flex flex-col gap-3">
      <h1 className="text-2xl font-bold">{strings.admin.title}</h1>
      {llmUsageDashboardEnabled() ? (
        <Link className="self-start text-slate-900 underline" to="/admin/usage">
          {strings.admin.toUsage}
        </Link>
      ) : (
        <p className="text-slate-600">{strings.admin.empty}</p>
      )}
    </section>
  )
}
