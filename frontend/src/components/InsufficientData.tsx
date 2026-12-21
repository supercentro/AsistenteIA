import { strings } from '../lib/strings.es'

/** A figure the API withheld: it is never drawn as zero and never gets a bar. */
export function InsufficientData() {
  return <span className="text-ink-muted italic">{strings.activity.insufficient}</span>
}
