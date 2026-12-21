import { strings } from '../lib/strings.es'
import { Icon } from './icons'

interface PrivacyNoteProps {
  minimumGroup: number
}

export function PrivacyNote({ minimumGroup }: PrivacyNoteProps) {
  return (
    <div className="flex gap-2 text-sm text-ink">
      <span aria-hidden="true" className="text-ink-muted">
        <Icon name="info" />
      </span>
      <p className="max-w-[110ch]">{strings.activity.note(minimumGroup)}</p>
    </div>
  )
}
