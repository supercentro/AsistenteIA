import { describe, expect, it } from 'vitest'
import { formatDifference } from './qualityFormat'

describe('formatDifference', () => {
  it('never writes a signed zero and keeps three decimals', () => {
    expect(formatDifference(0.1 + 0.2, 0.3)).toBe('0,000')
    expect(formatDifference(0.982, 0.981)).toBe('-0,001')
    expect(formatDifference(0.9, 0.95)).toBe('+0,050')
  })
})
