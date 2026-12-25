import { defineConfig, devices } from '@playwright/test'

const baseURL = process.env.E2E_BASE_URL ?? 'http://localhost:5173'

export default defineConfig({
  testDir: './e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  reporter: [['list']],
  use: { baseURL, trace: 'retain-on-failure' },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  // Reuses the docker compose frontend when it is already running; otherwise starts the dev server.
  webServer: {
    command: 'npm run dev',
    url: baseURL,
    reuseExistingServer: true,
    // The mocked suite stubs this origin with page.route; no backend is started.
    env: {
      VITE_API_URL: process.env.VITE_API_URL ?? 'http://localhost:8000/api/v1',
      // Only for this test server: the teacher activity page is hidden unless the flag is "true".
      VITE_TEACHER_ACTIVITY_ENABLED: 'true',
      VITE_TEACHER_TOPICS_ENABLED: 'true',
      VITE_TEACHER_SIGNALS_ENABLED: 'true',
      VITE_TEACHER_RECOMMENDATIONS_ENABLED: 'true',
      // Only for this test server: the panel of explanation preferences is hidden unless "true".
      VITE_STUDENT_PREFERENCES_ENABLED: 'true',
      // Only for this test server: the usage screen of an administrator and its link.
      VITE_LLM_USAGE_DASHBOARD_ENABLED: 'true',
      // Only for this test server: the quality screen of an administrator and its link.
      VITE_AI_QUALITY_DASHBOARD_ENABLED: 'true',
      // Only for this test server: the practice questions of a teacher.
      VITE_PRACTICE_QUESTIONS_ENABLED: 'true',
      VITE_STUDENT_PRACTICE_ENABLED: 'true',
      VITE_PRACTICE_HISTORY_ENABLED: 'true',
      VITE_LEARNING_PROGRESS_ENABLED: 'true',
      VITE_ADAPTIVE_RECOMMENDATIONS_ENABLED: 'true',
    },
  },
})
