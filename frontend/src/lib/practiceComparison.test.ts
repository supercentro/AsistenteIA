import { describe, expect, it } from 'vitest'
import { detail } from '../tests/practiceHistory'
import { compareAttempts } from './practiceComparison'

describe('compareAttempts', () => {
  it('orders the two by date and counts what changed among the shared questions', () => {
    const result = compareAttempts(detail(2, [true, false]), detail(1, [false, true]))

    expect([result.earlier.created_at < result.later.created_at, result.common]).toEqual([true, 2])
    expect([result.improved, result.worsened]).toEqual([1, 1])
  })

  it('does not compare a question answered at another revision', () => {
    const later = detail(2, [true, true])
    later.answers[0]!.revision = 2

    const result = compareAttempts(detail(1, [false, true]), later)

    expect([result.common, result.improved, result.worsened]).toEqual([1, 0, 0])
  })

  it('says when nothing is shared', () => {
    const later = detail(2, [true])
    later.answers[0]!.question_id = 'another'

    expect(compareAttempts(detail(1, [false, true]), later).common).toBe(0)
  })
})
