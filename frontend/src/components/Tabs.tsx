import { type KeyboardEvent, type ReactNode, useRef } from 'react'
import { FOCUS_RING } from '../lib/styles'

export interface TabItem<Id extends string> {
  id: Id
  label: string
}

interface TabsProps<Id extends string> {
  label: string
  items: readonly TabItem<Id>[]
  current: Id
  onSelect: (id: Id) => void
  children: ReactNode
}

/** Tabs with automatic activation: the arrows, Home and End move and select at once. */
export function Tabs<Id extends string>({
  label,
  items,
  current,
  onSelect,
  children,
}: TabsProps<Id>) {
  const buttons = useRef(new Map<Id, HTMLButtonElement>())

  function onKeyDown(event: KeyboardEvent) {
    const at = items.findIndex((item) => item.id === current)
    const target = {
      ArrowRight: at + 1,
      ArrowLeft: at - 1,
      Home: 0,
      End: items.length - 1,
    }[event.key]
    if (target === undefined) return
    event.preventDefault()
    const next = items[(target + items.length) % items.length]
    if (!next) return
    onSelect(next.id)
    buttons.current.get(next.id)?.focus()
  }

  return (
    <div className="flex min-w-0 flex-col gap-3">
      <div
        role="tablist"
        aria-label={label}
        className="flex flex-wrap gap-x-8 border-b border-line"
      >
        {items.map((item) => (
          <button
            key={item.id}
            ref={(element) => {
              if (element) buttons.current.set(item.id, element)
              else buttons.current.delete(item.id)
            }}
            type="button"
            role="tab"
            id={`tab-${item.id}`}
            aria-selected={item.id === current}
            aria-controls={item.id === current ? 'tab-panel' : undefined}
            tabIndex={item.id === current ? 0 : -1}
            onClick={() => onSelect(item.id)}
            onKeyDown={onKeyDown}
            className={`-mb-px min-h-11 border-b-[3px] border-transparent px-0.5 text-sm font-medium text-ink-muted hover:text-ink aria-selected:border-accent aria-selected:font-semibold aria-selected:text-accent ${FOCUS_RING}`}
          >
            {item.label}
          </button>
        ))}
      </div>
      <div
        role="tabpanel"
        id="tab-panel"
        aria-labelledby={`tab-${current}`}
        className="flex min-w-0 flex-col gap-3"
      >
        {children}
      </div>
    </div>
  )
}
