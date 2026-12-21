/** Decorative line icons: the text next to each one is its name. */
const PATHS = {
  subjects: 'M4 5a2 2 0 0 1 2-2h12v16H6a2 2 0 0 0-2 2V5Zm2 14h12',
  account: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-8 9a8 8 0 0 1 16 0',
  overview: 'M4 19V5m0 14h16M7 15l4-4 3 3 5-6',
  chat: 'M4 5h16v11H9l-5 4V5Z',
  practice: 'M9 11l3 3 8-8M20 12v8H4V4h11',
  history: 'M12 7v5l3 2M4 12a8 8 0 1 0 3-6L4 8m0-5v5h5',
  subjectHome: 'M3 7h6l2 2h10v10H3V7Z',
  materials: 'M6 3h8l4 4v14H6V3Zm8 0v4h4M9 13h6m-6 4h6',
  activity: 'M5 20v-7m7 7V4m7 16v-11',
  topics: 'M3 12V4h8l10 10-8 8L3 12Zm5-4h.01',
  signals: 'M12 4 2 20h20L12 4Zm0 6v4m0 3h.01',
  suggestions: 'M9 18h6m-5 3h4M12 3a6 6 0 0 0-3 11v1h6v-1a6 6 0 0 0-3-11Z',
  usage: 'M4 18a8 8 0 1 1 16 0M12 18l4-5',
  signOut: 'M10 4H4v16h6m4-4 4-4-4-4m4 4H9',
  menu: 'M4 6h16M4 12h16M4 18h16',
  remove: 'M4 7h16M10 3h4M6 7l1 14h10l1-14M10 11v6m4-6v6',
  collapse: 'M15 6l-6 6 6 6',
  expand: 'M9 6l6 6-6 6',
} as const

export type IconName = keyof typeof PATHS

export function Icon({ name }: { name: IconName }) {
  return (
    <svg
      aria-hidden="true"
      focusable="false"
      viewBox="0 0 24 24"
      className="h-5 w-5 shrink-0 fill-none stroke-current stroke-2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={PATHS[name]} />
    </svg>
  )
}
