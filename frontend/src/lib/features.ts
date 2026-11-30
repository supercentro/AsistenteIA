/**
 * Build-time switch of the teacher activity page (change `teacher-activity-dashboard`).
 *
 * It only hides the entry point: it is public and is not a security control, because the backend
 * (`TEACHER_ACTIVITY_ENABLED`) decides. Anything but the exact value `true` keeps it off.
 */
export function teacherActivityEnabled(): boolean {
  return import.meta.env.VITE_TEACHER_ACTIVITY_ENABLED === 'true'
}

/**
 * Switch of the topic pages (change `frequent-questions-and-topics`): needs the activity switch
 * too. Public and not a security control; `TEACHER_TOPICS_ENABLED` decides.
 */
export function teacherTopicsEnabled(): boolean {
  return teacherActivityEnabled() && import.meta.env.VITE_TEACHER_TOPICS_ENABLED === 'true'
}

/**
 * Switch of the experimental view of topics worth reviewing (change `learning-difficulty-signals`):
 * needs the two above. Public and not a security control; `TEACHER_SIGNALS_ENABLED` decides.
 */
export function teacherSignalsEnabled(): boolean {
  return teacherTopicsEnabled() && import.meta.env.VITE_TEACHER_SIGNALS_ENABLED === 'true'
}

/**
 * Switch of the suggestions to the teacher (change `teacher-pedagogical-recommendations`): needs
 * the three above, because it is made from the ranking and the learning signals. Public and not a
 * security control; the backend settings decide whether any figure is returned.
 */
export function teacherRecommendationsEnabled(): boolean {
  return teacherSignalsEnabled() && import.meta.env.VITE_TEACHER_RECOMMENDATIONS_ENABLED === 'true'
}
