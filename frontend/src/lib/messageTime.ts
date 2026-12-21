const TIME = new Intl.DateTimeFormat('es', { hour: '2-digit', minute: '2-digit' })
const DAY = new Intl.DateTimeFormat('es', { day: '2-digit', month: '2-digit', year: 'numeric' })

/** The time of a message in this browser's zone, with its date when it is not today. */
export function messageTime(createdAt: string, now: Date = new Date()): string | null {
  const when = new Date(createdAt)
  if (createdAt === '' || Number.isNaN(when.getTime())) return null
  const today = when.toDateString() === now.toDateString()
  return today ? TIME.format(when) : `${DAY.format(when)} ${TIME.format(when)}`
}
