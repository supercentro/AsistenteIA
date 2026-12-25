import type { IconName } from '../components/icons'
import type { UserRole } from '../types/api'
import {
  aiQualityDashboardEnabled,
  learningProgressEnabled,
  llmUsageDashboardEnabled,
  practiceHistoryEnabled,
  studentPracticeEnabled,
  teacherActivityEnabled,
  teacherRecommendationsEnabled,
  teacherSignalsEnabled,
  teacherTopicsEnabled,
} from './features'
import { strings } from './strings.es'

export interface Destination {
  to: string
  label: string
  icon: IconName
  /** Current only on its exact path, not on the screens below it. */
  end?: boolean
}

/**
 * What the navigation offers. It only hides entry points: the route guards and, above all, the
 * backend decide what each role may see.
 */
export function mainDestinations(role: UserRole | undefined): Destination[] {
  const text = strings.nav
  if (role === 'admin') {
    return [
      ...(llmUsageDashboardEnabled()
        ? [{ to: '/admin/usage', label: text.usage, icon: 'usage' } as const]
        : []),
      ...(aiQualityDashboardEnabled()
        ? [{ to: '/admin/quality', label: text.quality, icon: 'activity' } as const]
        : []),
    ]
  }
  return [
    { to: '/subjects', label: text.subjects, icon: 'subjects', end: true },
    { to: '/account', label: text.account, icon: 'account' },
    ...(role === 'student' && learningProgressEnabled()
      ? [{ to: '/practice-overview', label: text.overview, icon: 'overview' } as const]
      : []),
  ]
}

export function subjectDestinations(role: UserRole | undefined, subjectId: string): Destination[] {
  const base = `/subjects/${encodeURIComponent(subjectId)}`
  const text = strings.nav
  const item = (path: string, label: string, icon: IconName, end = false): Destination => ({
    to: `${base}${path}`,
    label,
    icon,
    end,
  })
  if (role === 'student') {
    return [
      item('/chat', text.chat, 'chat'),
      ...(studentPracticeEnabled() ? [item('/practice', text.practice, 'practice')] : []),
      ...(practiceHistoryEnabled() ? [item('/practice-history', text.history, 'history')] : []),
    ]
  }
  if (role !== 'teacher') return []
  return [
    item('', text.subjectHome, 'subjectHome', true),
    item('/documents', text.materials, 'materials'),
    ...(teacherActivityEnabled() ? [item('/activity', text.activity, 'activity', true)] : []),
    ...(teacherTopicsEnabled() ? [item('/activity/topics', text.topics, 'topics')] : []),
    ...(teacherSignalsEnabled() ? [item('/activity/signals', text.signals, 'signals')] : []),
    ...(teacherRecommendationsEnabled()
      ? [item('/activity/recommendations', text.suggestions, 'suggestions')]
      : []),
  ]
}
