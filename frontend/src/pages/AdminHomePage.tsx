import { strings } from '../lib/strings.es'

/** Start of an administrator. It requests nothing: there are no administration tools yet. */
export default function AdminHomePage() {
  return (
    <section className="flex flex-col gap-3">
      <h1 className="text-2xl font-bold">{strings.admin.title}</h1>
      <p className="text-slate-600">{strings.admin.empty}</p>
    </section>
  )
}
