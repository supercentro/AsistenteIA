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
  check: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Zm-4 9 3 3 5-6',
  compare: 'M4 8h15l-4-4m5 12H5l4 4',
  menu: 'M4 6h16M4 12h16M4 18h16',
  send: 'M4 4l17 8-17 8 3-8-3-8Zm3 8h14',
  plus: 'M12 5v14M5 12h14',
  assistant: 'M12 4v3M6 7h12v12H6V7Zm3 5h.01M15 12h.01M9 16h6M3 12v3m18-3v3',
  file: 'M6 3h8l4 4v14H6V3Zm8 0v4h4',
  upload: 'M12 16V4m-5 5 5-5 5 5M4 20h16',
  info: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Zm0 8v5m0-8h.01',
  people:
    'M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6Zm-6 9a6 6 0 0 1 12 0m1-15a3 3 0 0 1 0 6m2 3a6 6 0 0 1 3 6',
  pulse: 'M3 12h4l3-7 4 14 3-7h4',
  calls: 'M6 3h4l2 5-3 2a11 11 0 0 0 5 5l2-3 5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 4 5a2 2 0 0 1 2-2Z',
  retry: 'M4 12a8 8 0 0 1 14-5l2 2m0-5v5h-5m5 3a8 8 0 0 1-14 5l-2-2m0 5v-5h5',
  layers: 'M12 3 3 8l9 5 9-5-9-5Zm-9 9 9 5 9-5M3 16l9 5 9-5',
  cost: 'M3 12V4h8l10 10-8 8L3 12Zm5-4h.01',
  clock: 'M12 21a8 8 0 1 0 0-16 8 8 0 0 0 0 16Zm0-12v4l3 2M9 2h6',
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
