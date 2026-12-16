/** Class lists shared by components, and by links that look like controls. Colours are tokens. */
export const FOCUS_RING =
  'focus:outline-hidden focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:ring-accent'

/** A link inside running text. */
export const TEXT_LINK = `rounded-control text-accent underline underline-offset-4 hover:text-accent-hover ${FOCUS_RING}`

/** A link on its own line: it offers a 44 px target. */
export const STANDALONE_LINK = `inline-flex min-h-11 max-w-full items-center break-words text-sm [overflow-wrap:anywhere]! ${TEXT_LINK}`

const BUTTON_BASE = `inline-flex min-h-11 items-center justify-center rounded-control px-4 py-2 text-sm font-medium disabled:cursor-not-allowed disabled:opacity-60 ${FOCUS_RING}`

const BUTTON_VARIANTS = {
  primary: 'bg-accent text-on-accent hover:bg-accent-hover',
  secondary: 'border border-control-line bg-surface text-ink hover:bg-canvas',
  ghost: 'bg-transparent text-ink hover:bg-accent-soft',
  danger: 'bg-danger text-on-accent hover:bg-danger-hover',
} as const

export type ButtonVariant = keyof typeof BUTTON_VARIANTS

export function buttonClasses(variant: ButtonVariant): string {
  return `${BUTTON_BASE} ${BUTTON_VARIANTS[variant]}`
}

/** Text inputs and text areas. */
export const FIELD = `w-full rounded-control border border-control-line bg-surface px-3 py-2 text-ink aria-[invalid=true]:border-danger read-only:bg-canvas ${FOCUS_RING}`
