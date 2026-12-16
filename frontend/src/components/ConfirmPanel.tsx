import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Button } from './Button'

interface ConfirmPanelProps {
  /** Unique within the page: names the question for assistive technology. */
  id: string
  triggerLabel: string
  question: string
  body: string
  confirmLabel: string
  workingLabel: string
  cancelLabel: string
  /** The action of this very item is in flight. */
  pending: boolean
  /** Some action of the list is in flight: no confirm control may be used meanwhile. */
  busy: boolean
  onConfirm: () => void
  /** Extra content between the explanation and the controls, e.g. a field. */
  children?: ReactNode
  /** Called when the confirmation is cancelled, e.g. to forget what was typed in `children`. */
  onCancel?: () => void
  /** The action cannot be confirmed yet (for example, a required field is empty). */
  confirmDisabled?: boolean
  /** `false` for an action that deletes nothing: the confirm control is not styled as destructive. */
  destructive?: boolean
}

/**
 * Inline confirmation shared by the lists: a trigger that becomes a group with the question, a
 * body and confirm and cancel controls. The focus goes into the group and, on cancel, back to the
 * trigger. No modal and no dependency.
 */
export function ConfirmPanel({
  id,
  triggerLabel,
  question,
  body,
  confirmLabel,
  workingLabel,
  cancelLabel,
  pending,
  busy,
  onConfirm,
  children,
  onCancel,
  confirmDisabled = false,
  destructive = true,
}: ConfirmPanelProps) {
  const [confirming, setConfirming] = useState(false)
  const panelRef = useRef<HTMLDivElement>(null)
  const triggerRef = useRef<HTMLButtonElement>(null)
  const returnFocus = useRef(false)

  useEffect(() => {
    if (confirming) {
      panelRef.current?.focus()
    } else if (returnFocus.current) {
      returnFocus.current = false
      triggerRef.current?.focus()
    }
  }, [confirming])

  function cancel() {
    returnFocus.current = true
    setConfirming(false)
    onCancel?.()
  }

  if (!confirming) {
    return (
      <div>
        <Button
          ref={triggerRef}
          variant="secondary"
          className="max-w-full text-left [overflow-wrap:anywhere]"
          onClick={() => setConfirming(true)}
        >
          {triggerLabel}
        </Button>
      </div>
    )
  }

  const questionId = `confirm-${id}`
  return (
    <div
      ref={panelRef}
      role="group"
      aria-labelledby={questionId}
      tabIndex={-1}
      className="flex flex-col gap-2 rounded-card border border-danger-line bg-danger-soft p-3 focus:outline-hidden focus-visible:ring-2 focus-visible:ring-accent"
    >
      <p id={questionId} className="break-words font-medium text-danger-ink [unicode-bidi:isolate]">
        {question}
      </p>
      <p className="text-sm text-danger-ink">{body}</p>
      {children}
      <div className="flex flex-wrap gap-2">
        <Button
          variant={destructive ? 'danger' : 'primary'}
          pending={pending}
          disabled={busy || confirmDisabled}
          onClick={onConfirm}
        >
          {pending ? workingLabel : confirmLabel}
        </Button>
        <Button variant="secondary" disabled={pending} onClick={cancel}>
          {cancelLabel}
        </Button>
      </div>
    </div>
  )
}
