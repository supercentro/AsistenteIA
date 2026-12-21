import { strings } from '../lib/strings.es'

interface PrivacyNoteProps {
  minimumGroup: number
}

export function PrivacyNote({ minimumGroup }: PrivacyNoteProps) {
  return (
    <p className="rounded-control border border-line bg-canvas p-3 text-sm text-ink">
      {strings.activity.note(minimumGroup)}
    </p>
  )
}
