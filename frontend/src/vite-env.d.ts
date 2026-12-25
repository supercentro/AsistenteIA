/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_URL: string
  /** Public build-time switch of the teacher activity page; any value but "true" keeps it off. */
  readonly VITE_TEACHER_ACTIVITY_ENABLED?: string
  readonly VITE_TEACHER_TOPICS_ENABLED?: string
  readonly VITE_TEACHER_SIGNALS_ENABLED?: string
  readonly VITE_TEACHER_RECOMMENDATIONS_ENABLED?: string
  /** Public build-time switch of the explanation preferences panel; only "true" turns it on. */
  readonly VITE_STUDENT_PREFERENCES_ENABLED?: string
  readonly VITE_LLM_USAGE_DASHBOARD_ENABLED?: string
  /** Public build-time switch of the practice questions; only "true" turns it on. */
  readonly VITE_PRACTICE_QUESTIONS_ENABLED?: string
  readonly VITE_STUDENT_PRACTICE_ENABLED?: string
  readonly VITE_PRACTICE_HISTORY_ENABLED?: string
  readonly VITE_LEARNING_PROGRESS_ENABLED?: string
  readonly VITE_ADAPTIVE_RECOMMENDATIONS_ENABLED?: string
  readonly VITE_AI_QUALITY_DASHBOARD_ENABLED?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
