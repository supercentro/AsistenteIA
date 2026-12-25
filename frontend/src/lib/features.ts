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

/**
 * Switch of the usage dashboard of an administrator (change `llm-usage-dashboard`). It only hides
 * the screen and its link: the role and the backend `LLM_USAGE_DASHBOARD_ENABLED` decide.
 */
export function llmUsageDashboardEnabled(): boolean {
  return import.meta.env.VITE_LLM_USAGE_DASHBOARD_ENABLED === 'true'
}

/**
 * Switch of the explanation preferences of a student (change `student-learning-profile`). It only
 * hides the panel that reads and edits them: the backend `STUDENT_PREFERENCES_ENABLED` decides. The
 * deletion of every preference on the account page does not depend on it (decision Q11). Anything
 * but the exact value `true` keeps it off.
 */
export function studentPreferencesEnabled(): boolean {
  return import.meta.env.VITE_STUDENT_PREFERENCES_ENABLED === 'true'
}

/**
 * Switch of the practice questions of a teacher (change `practice-question-bank`). Public and not a
 * security control: the backend `PRACTICE_QUESTIONS_ENABLED` decides. Only `true` turns it on.
 */
export function practiceQuestionsEnabled(): boolean {
  return import.meta.env.VITE_PRACTICE_QUESTIONS_ENABLED === 'true'
}

/**
 * Switch of the practice of students (change `student-practice-questions`). It needs the practice
 * questions too, like the backend, which decides. Only `true` turns it on.
 */
export function studentPracticeEnabled(): boolean {
  return practiceQuestionsEnabled() && import.meta.env.VITE_STUDENT_PRACTICE_ENABLED === 'true'
}

/**
 * Switch of the saved practice (change `practice-assessment`). It needs the practice of students.
 * The deletion of everything from the account page does not depend on it. Only `true` turns it on.
 */
export function practiceHistoryEnabled(): boolean {
  return studentPracticeEnabled() && import.meta.env.VITE_PRACTICE_HISTORY_ENABLED === 'true'
}

/**
 * Switch of the progress views of the saved practice (change `student-learning-progress`). It needs
 * the saved practice, like the backend, which decides. Only `true` turns it on.
 */
export function learningProgressEnabled(): boolean {
  return practiceHistoryEnabled() && import.meta.env.VITE_LEARNING_PROGRESS_ENABLED === 'true'
}

/**
 * Switch of the suggestions of what to practise next (change `adaptive-learning-recommendations`).
 * It needs the progress views, like the backend, which decides. Only `true` turns it on.
 */
export function adaptiveRecommendationsEnabled(): boolean {
  return (
    learningProgressEnabled() && import.meta.env.VITE_ADAPTIVE_RECOMMENDATIONS_ENABLED === 'true'
  )
}

/**
 * Switch of the quality screen of an administrator (change `ai-quality-dashboard`). It only hides
 * the screen and its link: the role and the backend `AI_QUALITY_DASHBOARD_ENABLED` decide.
 */
export function aiQualityDashboardEnabled(): boolean {
  return import.meta.env.VITE_AI_QUALITY_DASHBOARD_ENABLED === 'true'
}
