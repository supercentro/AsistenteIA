import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  studentPreferencesEnabled,
  teacherActivityEnabled,
  teacherRecommendationsEnabled,
} from './features'

describe('teacherActivityEnabled', () => {
  afterEach(() => {
    vi.unstubAllEnvs()
  })

  it('is off when the variable is absent', () => {
    expect(teacherActivityEnabled()).toBe(false)
  })

  it.each(['', 'false', 'TRUE', '1', 'yes', ' true'])('is off for %j', (value) => {
    vi.stubEnv('VITE_TEACHER_ACTIVITY_ENABLED', value)

    expect(teacherActivityEnabled()).toBe(false)
  })

  it('is on only for the exact value true', () => {
    vi.stubEnv('VITE_TEACHER_ACTIVITY_ENABLED', 'true')

    expect(teacherActivityEnabled()).toBe(true)
  })
})

describe('teacherRecommendationsEnabled', () => {
  afterEach(() => {
    vi.unstubAllEnvs()
  })

  function all(activity: string, topics: string, signals: string, view: string) {
    vi.stubEnv('VITE_TEACHER_ACTIVITY_ENABLED', activity)
    vi.stubEnv('VITE_TEACHER_TOPICS_ENABLED', topics)
    vi.stubEnv('VITE_TEACHER_SIGNALS_ENABLED', signals)
    vi.stubEnv('VITE_TEACHER_RECOMMENDATIONS_ENABLED', view)
  }

  it('is off when no variable is set', () => {
    expect(teacherRecommendationsEnabled()).toBe(false)
  })

  it.each(['', 'false', 'TRUE', '1', 'yes', ' true'])('is off for %j', (value) => {
    all('true', 'true', 'true', value)

    expect(teacherRecommendationsEnabled()).toBe(false)
  })

  it('needs its own switch and the three it builds on', () => {
    all('true', 'true', 'true', 'true')
    expect(teacherRecommendationsEnabled()).toBe(true)

    for (const off of [0, 1, 2]) {
      const values: [string, string, string, string] = ['true', 'true', 'true', 'true']
      values[off] = 'false'
      all(...values)
      expect(teacherRecommendationsEnabled()).toBe(false)
    }
  })
})

describe('studentPreferencesEnabled', () => {
  afterEach(() => {
    vi.unstubAllEnvs()
  })

  it('is off when the variable is absent', () => {
    expect(studentPreferencesEnabled()).toBe(false)
  })

  it.each(['', 'false', 'TRUE', '1', 'yes', ' true'])('is off for %j', (value) => {
    vi.stubEnv('VITE_STUDENT_PREFERENCES_ENABLED', value)

    expect(studentPreferencesEnabled()).toBe(false)
  })

  it('is on only for the exact value true, and independent of the teacher switches', () => {
    vi.stubEnv('VITE_STUDENT_PREFERENCES_ENABLED', 'true')

    expect(studentPreferencesEnabled()).toBe(true)
    expect(teacherActivityEnabled()).toBe(false)
  })
})
