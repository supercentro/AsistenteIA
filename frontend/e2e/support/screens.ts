import type { Page } from '@playwright/test'
import type { components } from '../../src/types/api.generated.ts'
import { DEEPEVAL_ID, runDetail, runList } from '../../src/tests/quality.ts'
import { usage } from '../../src/tests/usage.ts'
import {
  mockApi,
  signInHandlers,
  student,
  subject,
  teacher,
  unconsentedStudent,
  type Handlers,
} from './mockApi.ts'

/**
 * Every screen of the application with fictitious data, one entry per screen, so that layout,
 * theme and screenshot checks cover the same list (change redesign-interface-themes-and-navigation).
 */
type Schemas = components['schemas']
type User = Schemas['User']

export const SUBJECT = subject({
  name: 'Bases de Datos',
  description: 'Modelo relacional, normalización y transacciones.',
})
const BASE = `/subjects/${SUBJECT.id}`
export const DOCUMENT = '99999999-9999-4999-8999-999999999999'
const ATTEMPT = 'aaaaaaaa-aaaa-4aaa-8aaa-000000000001'
const WHEN = '2026-11-20T10:00:00Z'
const PASSWORD = 'a-very-long-password'

export const admin: User = {
  ...teacher,
  name: 'Alex Admin',
  email: 'admin@example.com',
  role: 'admin',
}

const WINDOW: Schemas['TopicRankingResponse']['window'] = {
  start: '2026-01-05',
  end: '2026-03-29',
  granularity: 'week',
  weeks: 12,
}
const TOPIC = {
  topic_id: '11111111-1111-4111-8111-111111111111',
  title: 'Normalización de relaciones',
  document_id: DOCUMENT,
  filename: 'unidad-3-formas-normales.pdf',
  start_page: 1,
  end_page: 4,
  counted_since: '2026-01-05',
}
const ok = (body: unknown) => () => ({ status: 200, body })

const DOCUMENTS = [
  ['unidad-3-formas-normales.pdf', 'ready', 42],
  ['guia-practica.pdf', 'processing', 0],
  ['apunte-escaneado.pdf', 'failed', 0],
].map(([filename, status, chunks], index) => ({
  id: index === 0 ? DOCUMENT : `88888888-8888-4888-8888-88888888888${index}`,
  subject_id: SUBJECT.id,
  filename,
  content_type: 'application/pdf',
  size_bytes: 245_760,
  status,
  chunks_count: chunks,
  error_code: status === 'failed' ? 'NO_TEXT' : null,
  error_message: null,
  created_at: WHEN,
}))

const question = {
  id: 'bbbbbbbb-bbbb-4bbb-8bbb-000000000001',
  revision: 1,
  text: '¿Qué garantiza la tercera forma normal?',
  options: ['Sin dependencias transitivas', 'Sin filas', 'Sin claves', 'Sin columnas'],
  correct_option: 0,
  explanation: 'Los atributos no clave dependen solo de la clave.',
  topic: { title: 'Normalización', start_page: 2, end_page: 4 },
  sources: [{ page_number: 2, snippet: 'La tercera forma normal elimina dependencias.' }],
}
const summary = {
  id: ATTEMPT,
  document_id: DOCUMENT,
  filename: 'apunte.pdf',
  created_at: WHEN,
  answered: 3,
  correct: 2,
  percent: 67,
}
const point = (n: number, correct: number, cumulative: number, answered: number) => ({
  attempt_id: `00000000-0000-4000-8000-00000000e00${n}`,
  created_at: `2026-12-1${n}T10:00:00Z`,
  answered: 2,
  correct,
  session_percent: correct * 50,
  cumulative_answered: answered,
  cumulative_correct: cumulative,
  cumulative_percent: Math.round((cumulative * 100) / answered),
})

const studentHandlers: Handlers = {
  ...signInHandlers(student, [SUBJECT]),
  [`GET ${BASE}`]: ok(SUBJECT),
  [`GET ${BASE}/preferences`]: ok({
    subject_id: SUBJECT.id,
    answer_length: null,
    explanation_style: null,
    updated_at: null,
  }),
  'GET /conversations': ok([
    {
      id: 'c1',
      subject_id: SUBJECT.id,
      created_at: WHEN,
      last_message_preview: '¿Qué es la tercera forma normal?',
    },
  ]),
  'GET /conversations/c1/messages': ok([
    {
      id: 'u1',
      role: 'user',
      content: '¿Qué es la tercera forma normal?',
      created_at: WHEN,
      sources: [],
    },
    {
      id: 'a1',
      role: 'assistant',
      content: 'Una relación está en 3FN cuando no tiene dependencias transitivas [1].',
      created_at: WHEN,
      attribution: 'cited',
      sources: [
        {
          chunk_id: 'k',
          document_id: DOCUMENT,
          filename: 'unidad-3-formas-normales.pdf',
          page_number: 3,
          rank: 1,
          snippet: 'La tercera forma normal elimina las dependencias transitivas.',
        },
      ],
    },
  ]),
  [`GET ${BASE}/practice`]: ok({
    items: [{ document_id: DOCUMENT, filename: 'apunte.pdf', question_count: 3 }],
  }),
  [`GET ${BASE}/practice/${DOCUMENT}`]: ok({ filename: 'apunte.pdf', items: [question] }),
  [`GET ${BASE}/practice-history`]: ok({ items: [summary], total: 1 }),
  [`GET ${BASE}/practice-history/${ATTEMPT}`]: ok({
    ...summary,
    answers: [
      {
        question_id: question.id,
        revision: 1,
        selected_option: 1,
        is_correct: false,
        topic: question.topic,
        question: null,
      },
    ],
  }),
  [`GET ${BASE}/practice-progress`]: ok({
    attempts: 1,
    subject: { answered: 3, correct: 2, percent: 67 },
    topics: [
      {
        document_id: DOCUMENT,
        filename: 'apunte.pdf',
        title: 'Normalización',
        answered: 3,
        correct: 2,
        percent: 67,
        suggestion: 'reinforce',
        few: false,
      },
    ],
  }),
  [`GET ${BASE}/practice-recommendations`]: ok({
    attempts: 1,
    total: 1,
    items: [
      {
        kind: 'reinforce',
        document_id: DOCUMENT,
        filename: 'apunte.pdf',
        title: 'Normalización',
        answered: 3,
        correct: 1,
        published: null,
        few: false,
      },
    ],
  }),
  [`GET ${BASE}/practice-evolution/${DOCUMENT}`]: ok({
    document_id: DOCUMENT,
    filename: 'apunte.pdf',
    points: [point(1, 0, 0, 2), point(2, 1, 1, 4), point(3, 2, 4, 6)],
    change_points: 67,
    coverage: { answered: 4, published: 10 },
  }),
  'GET /users/me/practice-overview': ok({
    items: [
      {
        subject_id: SUBJECT.id,
        subject_name: SUBJECT.name,
        attempts: 3,
        last_practised_at: WHEN,
        answered: 6,
        correct: 4,
        percent: 67,
      },
    ],
    total: 1,
  }),
}

const teacherHandlers: Handlers = {
  ...signInHandlers(teacher, [SUBJECT]),
  [`GET ${BASE}`]: ok(SUBJECT),
  [`GET ${BASE}/documents`]: ok(DOCUMENTS),
  [`GET ${BASE}/enrollments`]: ok([
    {
      id: '55555555-5555-4555-8555-555555555555',
      subject_id: SUBJECT.id,
      student_id: student.id,
      student_email: student.email,
      created_at: WHEN,
    },
  ]),
  [`GET ${BASE}/documents/${DOCUMENT}/practice-questions`]: ok({
    items: [
      {
        ...question,
        document_id: DOCUMENT,
        state: 'draft',
        topic: null,
        created_at: WHEN,
        updated_at: WHEN,
      },
    ],
    topics: [],
  }),
  [`GET ${BASE}/documents/${DOCUMENT}/topics`]: ok({
    document_id: DOCUMENT,
    filename: 'unidad-3-formas-normales.pdf',
    editable: true,
    reason: null,
    last_page: 12,
    revision: 1,
    source: 'teacher',
    counting_from: '2026-01-05',
    topics: [{ title: 'Normalización', start_page: 1, end_page: 4 }],
  }),
  [`GET ${BASE}/activity`]: ok({
    window: WINDOW,
    minimum_group: 5,
    enrolled_students: 12,
    active_students: 8,
    questions: [
      { period_start: '2026-03-02', count: 14 },
      { period_start: '2026-03-09', count: null },
      { period_start: '2026-03-16', count: 9 },
      { period_start: '2026-03-23', count: 7 },
    ],
    no_material_rate: 0.2,
    no_cited_source_rate: 0.45,
    documents: [{ document_id: DOCUMENT, filename: 'guia-practica.pdf', cited_appearances: 6 }],
    suppressed: true,
  }),
  [`GET ${BASE}/activity/topics`]: ok({
    window: WINDOW,
    minimum_group: 5,
    topics_defined: 1,
    topics: [{ ...TOPIC, answers: 18, also_in: [] }],
    documents_without_topics: [],
    restarted_documents: [],
  }),
  [`GET ${BASE}/activity/signals`]: ok({
    window: WINDOW,
    minimum_group: 5,
    inheritance_gap_minutes: 30,
    catalogue_version: 'v3-draft',
    topics_defined: 1,
    topics: [{ ...TOPIC, students_asked: 13, students_with_signal: 6 }],
    documents_without_topics: [],
    restarted_documents: [],
  }),
}

const adminHandlers: Handlers = {
  ...signInHandlers(admin),
  'GET /admin/llm-usage': ok(usage()),
  'GET /admin/rag-quality/runs': ok(runList()),
  [`GET /admin/rag-quality/runs/${DEEPEVAL_ID}`]: ok(runDetail()),
}

export interface Screen {
  name: string
  open: (page: Page) => Promise<void>
}

/** The session lives in memory only, so a page load would end it: navigate inside the app. */
export async function goInApp(page: Page, path: string) {
  await page.evaluate((target) => {
    window.history.pushState({}, '', target)
    window.dispatchEvent(new PopStateEvent('popstate'))
  }, path)
}

export async function signIn(page: Page, user: User) {
  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill(user.email)
  await page.getByLabel('Contraseña').fill(PASSWORD)
  await page.getByRole('button', { name: 'Entrar' }).click()
  await page.waitForURL((url) => url.pathname !== '/login')
}

/** The screen is drawn once its heading is there and nothing is loading. */
async function settled(page: Page) {
  await page.getByRole('heading', { level: 1 }).waitFor()
  await page.waitForLoadState('networkidle')
}

const anonymous = (name: string, path: string): Screen => ({
  name,
  open: async (page) => {
    await mockApi(page, {})
    await page.goto(path)
    await settled(page)
  },
})

const signedIn = (
  name: string,
  user: User,
  handlers: Handlers,
  path: string,
  then?: (page: Page) => Promise<void>,
): Screen => ({
  name,
  open: async (page) => {
    await mockApi(page, handlers)
    await signIn(page, user)
    await goInApp(page, path)
    await settled(page)
    await then?.(page)
  },
})

export const SCREENS: readonly Screen[] = [
  anonymous('login', '/login'),
  anonymous('register', '/register'),
  anonymous('privacy', '/privacy'),
  anonymous('not-found', '/no-existe'),
  {
    name: 'login-mfa',
    open: async (page) => {
      await mockApi(page, {
        'POST /auth/login': ok({ mfa_required: true, challenge: 'e2e', expires_in: 300 }),
      })
      await page.goto('/login')
      await page.getByLabel('Correo electrónico').fill(admin.email)
      await page.getByLabel('Contraseña').fill(PASSWORD)
      await page.getByRole('button', { name: 'Entrar' }).click()
      await page.getByLabel('Código de verificación').waitFor()
    },
  },
  signedIn('consent', unconsentedStudent, signInHandlers(unconsentedStudent), '/consent'),
  signedIn('student-subjects', student, studentHandlers, '/subjects'),
  signedIn('student-account', student, studentHandlers, '/account'),
  signedIn('student-chat', student, studentHandlers, `${BASE}/chat`, async (page) => {
    const toggle = page.getByRole('button', { name: 'Mostrar u ocultar conversaciones' })
    if (await toggle.isVisible()) await toggle.click()
    await page
      .getByRole('button', { name: '¿Qué es la tercera forma normal?', exact: true })
      .click()
    await page.getByText('Material citado en la respuesta').first().waitFor()
  }),
  signedIn('student-practice-list', student, studentHandlers, `${BASE}/practice`),
  signedIn('student-practice-run', student, studentHandlers, `${BASE}/practice/${DOCUMENT}`),
  signedIn('student-practice-history', student, studentHandlers, `${BASE}/practice-history`),
  signedIn(
    'student-practice-attempt',
    student,
    studentHandlers,
    `${BASE}/practice-history/${ATTEMPT}`,
  ),
  signedIn('student-practice-overview', student, studentHandlers, '/practice-overview'),
  signedIn(
    'student-practice-evolution',
    student,
    studentHandlers,
    `${BASE}/practice-evolution/${DOCUMENT}`,
  ),
  signedIn('forbidden', student, studentHandlers, BASE),
  signedIn('teacher-subjects', teacher, teacherHandlers, '/subjects'),
  signedIn('teacher-account', teacher, teacherHandlers, '/account'),
  signedIn('teacher-subject', teacher, teacherHandlers, BASE),
  signedIn('teacher-materials', teacher, teacherHandlers, `${BASE}/documents`),
  signedIn(
    'teacher-practice-questions',
    teacher,
    teacherHandlers,
    `${BASE}/documents/${DOCUMENT}/practice`,
  ),
  signedIn(
    'teacher-document-topics',
    teacher,
    teacherHandlers,
    `${BASE}/documents/${DOCUMENT}/topics`,
  ),
  signedIn('teacher-activity', teacher, teacherHandlers, `${BASE}/activity`),
  signedIn('teacher-topics', teacher, teacherHandlers, `${BASE}/activity/topics`),
  signedIn('teacher-signals', teacher, teacherHandlers, `${BASE}/activity/signals`),
  signedIn('teacher-recommendations', teacher, teacherHandlers, `${BASE}/activity/recommendations`),
  signedIn('admin-home', admin, adminHandlers, '/admin'),
  signedIn('admin-usage', admin, adminHandlers, '/admin/usage'),
  signedIn('admin-quality', admin, adminHandlers, '/admin/quality'),
  signedIn('admin-quality-runs', admin, adminHandlers, '/admin/quality?tab=runs'),
  signedIn('admin-quality-cases', admin, adminHandlers, '/admin/quality?tab=cases'),
]
