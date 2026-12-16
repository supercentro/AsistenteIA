/**
 * Evidence script of change ui-minimalist-redesign: screenshots with a mocked API and fictitious data.
 * Copy it to frontend/e2e/zz-screenshots.spec.ts and run it with SHOTS_DIR set to the output folder.
 */
import { test, type Page } from '@playwright/test'
import { mockApi, signInHandlers, student, subject, teacher, unconsentedStudent } from './support/mockApi.ts'

const DIR = process.env.SHOTS_DIR ?? 'shots'
const SUBJECT = subject({ name: 'Biología General', description: 'Material de la cursada 2026.' })
const OTHER = subject({ id: '33333333-3333-4333-8333-333333333334', name: 'Bases de Datos' })
const BASE = `/subjects/${SUBJECT.id}`
const DOCUMENT = '99999999-9999-4999-8999-999999999999'
const WHEN = '2026-11-20T10:00:00Z'

async function shot(page: Page, name: string) {
  for (const width of [360, 768, 1280]) {
    await page.setViewportSize({ width, height: 800 })
    await page.screenshot({ path: `${DIR}/${name}-${width}.png`, fullPage: true })
  }
  await page.setViewportSize({ width: 1280, height: 800 })
}

async function signIn(page: Page) {
  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill('ana@example.com')
  await page.getByLabel('Contraseña').fill('a-very-long-password')
  await page.getByRole('button', { name: 'Entrar' }).click()
}

const handlers = {
  'GET /conversations': () => ({
    status: 200,
    body: [{ id: 'c1', subject_id: SUBJECT.id, created_at: WHEN, last_message_preview: '¿Qué función cumplen las mitocondrias?' }],
  }),
  'GET /conversations/c1/messages': () => ({
    status: 200,
    body: [
      { id: 'u1', role: 'user', content: '¿Qué función cumplen las mitocondrias?', created_at: WHEN, sources: [] },
      {
        id: 'a1', role: 'assistant', content: 'Las mitocondrias producen la energía de la célula [1].', created_at: WHEN,
        attribution: 'cited',
        sources: [{ chunk_id: 'k', document_id: 'd', filename: 'mitocondrias.pdf', page_number: 3, rank: 1, snippet: 'Las mitocondrias producen ATP.' }],
      },
    ],
  }),
  [`GET ${BASE}`]: () => ({ status: 200, body: SUBJECT }),
  [`GET ${BASE}/preferences`]: () => ({ status: 200, body: { answer_length: 'brief', explanation_style: null } }),
  [`GET ${BASE}/enrollments`]: () => ({ status: 200, body: [] }),
  [`GET ${BASE}/documents`]: () => ({
    status: 200,
    body: [{ id: DOCUMENT, subject_id: SUBJECT.id, filename: 'mitocondrias.pdf', content_type: 'application/pdf', size_bytes: 2048, status: 'ready', error_code: null, error_message: null, chunks_count: 3, created_at: WHEN }],
  }),
  [`GET ${BASE}/practice`]: () => ({ status: 200, body: { items: [{ document_id: DOCUMENT, filename: 'mitocondrias.pdf', question_count: 3 }] } }),
}

test('public pages', async ({ page }) => {
  await mockApi(page, {})
  for (const name of ['login', 'register', 'privacy']) {
    await page.goto(`/${name}`)
    await page.getByRole('heading', { level: 1 }).waitFor()
    await shot(page, name)
  }
})

test('consent', async ({ page }) => {
  await mockApi(page, signInHandlers(unconsentedStudent, [SUBJECT]))
  await signIn(page)
  await page.getByRole('checkbox').waitFor()
  await shot(page, 'consent')
})

test('student screens', async ({ page }) => {
  await mockApi(page, { ...signInHandlers(student, [SUBJECT, OTHER]), ...handlers })
  await signIn(page)
  await page.getByRole('link', { name: 'Preguntar sobre Biología General' }).waitFor()
  await shot(page, 'subjects-student')
  await page.getByRole('link', { name: 'Preguntar sobre Biología General' }).click()
  await page.getByRole('button', { name: '¿Qué función cumplen las mitocondrias?', exact: true }).click()
  await page.getByText('producen la energía').waitFor()
  await shot(page, 'chat')
  await page.getByRole('link', { name: 'Asignaturas' }).first().click()
  await page.getByRole('link', { name: 'Practicar con preguntas de Biología General' }).click()
  await page.getByRole('link', { name: 'Practicar con mitocondrias.pdf' }).waitFor()
  await shot(page, 'practice')
  await page.getByRole('link', { name: 'Mi cuenta' }).click()
  await page.getByRole('heading', { level: 1 }).waitFor()
  await page.waitForLoadState('networkidle')
  await shot(page, 'account')
})

test('teacher screens', async ({ page }) => {
  await mockApi(page, { ...signInHandlers(teacher, [SUBJECT, OTHER]), ...handlers })
  await signIn(page)
  await page.getByRole('link', { name: 'Biología General' }).waitFor()
  await shot(page, 'subjects-teacher')
  await page.getByRole('link', { name: 'Biología General' }).click()
  await page.getByText('mitocondrias.pdf').first().waitFor()
  await shot(page, 'teacher-subject')
})
