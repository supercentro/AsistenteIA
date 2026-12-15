import type { AttemptDetail } from '../types/api'

export interface AttemptComparison {
  earlier: AttemptDetail
  later: AttemptDetail
  /** Questions both answered at the same revision. */
  common: number
  /** Among them, wrong before and right after, and the reverse. */
  improved: number
  worsened: number
}

/** Two attempts of one document, compared in the browser. Nothing is computed about ability. */
export function compareAttempts(one: AttemptDetail, other: AttemptDetail): AttemptComparison {
  const [earlier, later] =
    Date.parse(one.created_at) <= Date.parse(other.created_at) ? [one, other] : [other, one]
  const before = new Map(
    earlier.answers.map((answer) => [`${answer.question_id}/${answer.revision}`, answer]),
  )
  let common = 0
  let improved = 0
  let worsened = 0
  for (const answer of later.answers) {
    const previous = before.get(`${answer.question_id}/${answer.revision}`)
    if (!previous) continue
    common += 1
    if (!previous.is_correct && answer.is_correct) improved += 1
    if (previous.is_correct && !answer.is_correct) worsened += 1
  }
  return { earlier, later, common, improved, worsened }
}
