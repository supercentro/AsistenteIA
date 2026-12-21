import { randomBytes, randomUUID } from 'node:crypto'
import { expect, test, type Page } from '@playwright/test'

/**
 * The main flow of the product against a REAL stack, through the interface: a teacher creates a
 * subject, uploads a file, the worker processes it, the teacher enrols a student, the student asks
 * and reads the answer with its source; a student who is not enrolled is denied.
 *
 * Skipped unless E2E_REAL_BACKEND=1 and a teacher account is given (teachers are created from the
 * command line). It is run by the job `privileges` of CI with the restricted database roles, the
 * fake embedder and the test model of `backend/tests/e2e_app.py`; no external model is called:
 *
 *   bash .github/scripts/privilege_gate.sh browser-flow     (see docs/development_guide.md)
 *
 * Fictitious data only, on a disposable database: the run does not clean up its rows.
 */
const API = process.env.E2E_API_URL ?? 'http://localhost:8000/api/v1'
const enabled = process.env.E2E_REAL_BACKEND === '1'
const teacherEmail = process.env.E2E_TEACHER_EMAIL
const teacherPassword = process.env.E2E_TEACHER_PASSWORD

// The token exists only inside the uploaded file: it is in no question and no title.
const token = randomBytes(6).toString('hex')
const run = randomUUID().slice(0, 8)
const subjectName = `E2E Laboratorio ${run}`
const filename = `apuntes-${run}.txt`
const sentence = `El protocolo Zafiro registra la clave ${token} en el cuaderno del laboratorio.`
const question = 'Que registra el protocolo Zafiro en el cuaderno del laboratorio?'
const password = `pw-${randomUUID()}`
const enrolled = `e2e-inscrito-${run}@example.com`
const outsider = `e2e-externo-${run}@example.com`

async function register(page: Page, email: string) {
  await page.goto('/register')
  await page.getByLabel('Nombre').fill('Estudiante E2E')
  await page.getByLabel('Correo electrónico').fill(email)
  await page.getByLabel('Contraseña').fill(password)
  await page.getByRole('button', { name: 'Crear cuenta' }).click()
  await expect(page).toHaveURL(/\/login$/)
}

async function signIn(page: Page, email: string, secret: string) {
  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill(email)
  await page.getByLabel('Contraseña').fill(secret)
  await page.getByRole('button', { name: 'Entrar' }).click()
}

async function acceptConsent(page: Page) {
  await expect(page).toHaveURL(/\/consent$/)
  await page.getByRole('checkbox').check()
  await page.getByRole('button', { name: 'Aceptar y continuar' }).click()
  await expect(page.getByRole('heading', { level: 1, name: 'Mis asignaturas' })).toBeVisible()
}

test.describe('main flow on the real backend', () => {
  test.skip(
    !enabled || !teacherEmail || !teacherPassword,
    'set E2E_REAL_BACKEND=1, E2E_TEACHER_EMAIL and E2E_TEACHER_PASSWORD to enable this suite',
  )
  // The second test needs the subject the first one creates.
  test.describe.configure({ mode: 'serial' })
  let subjectId = ''

  test('upload, processing, enrolment, question and answer with its source', async ({ page }) => {
    test.setTimeout(120_000)
    await register(page, enrolled)

    await signIn(page, teacherEmail as string, teacherPassword as string)
    await page.getByLabel('Nombre').fill(subjectName)
    await page.getByRole('button', { name: 'Crear asignatura' }).click()
    await page.getByRole('link', { name: subjectName }).click()
    await expect(page.getByRole('heading', { level: 1, name: subjectName })).toBeVisible()
    subjectId = new URL(page.url()).pathname.split('/')[2]
    await page.getByRole('link', { name: 'Ver materiales' }).click()

    await page.getByLabel('Archivo').setInputFiles({
      name: filename,
      mimeType: 'text/plain',
      buffer: Buffer.from(`${sentence} `.repeat(6)),
    })
    await page.getByRole('button', { name: 'Subir documento' }).click()
    const row = page.getByRole('listitem').filter({ hasText: filename })
    await expect(row.getByText('Listo')).toBeVisible({ timeout: 60_000 })
    await expect(row.getByText(/\d+ fragmentos?/)).toBeVisible()
    await page
      .getByRole('navigation', { name: 'Ruta de navegación' })
      .getByRole('link', { name: subjectName })
      .click()

    await page.getByLabel('Correo electrónico del estudiante').fill(enrolled)
    await page.getByRole('button', { name: 'Inscribir estudiante' }).click()
    await expect(
      page
        .getByRole('list', { name: 'Estudiantes inscritos en la asignatura' })
        .getByText(enrolled, { exact: true }),
    ).toBeVisible()
    await page.getByRole('button', { name: 'Cerrar sesión' }).click()

    expect(question).not.toContain(token)
    expect(question).not.toMatch(/\[\d+\]/)
    // Below 1280 px the sources stay under each answer (wider, they are in the side panel).
    await page.setViewportSize({ width: 1100, height: 720 })
    await signIn(page, enrolled, password)
    await acceptConsent(page)
    await page.getByRole('link', { name: `Preguntar sobre ${subjectName}` }).click()
    await page.getByRole('textbox', { name: 'Pregunta' }).fill(question)
    await page.getByRole('button', { name: 'Enviar' }).click()

    const log = page.getByRole('log', { name: 'Mensajes de la conversación' })
    // The answer quotes the processed file, so it carries the token the question never had.
    await expect(log.getByText(sentence, { exact: false }).first()).toBeVisible({
      timeout: 30_000,
    })
    await expect(log.getByText('Material citado en la respuesta')).toBeVisible()
    // The list labels the conversation by the start of its first question.
    await expect(
      page
        .getByRole('list', { name: 'Conversaciones de la asignatura' })
        .getByRole('button', { name: question, exact: true }),
    ).toBeVisible()
    await expect(log.getByText(filename).first()).toBeVisible()
    await log.getByText('Ver fragmento').first().click()
    await expect(log.locator('details[open]').first()).toContainText(token)
  })

  test('a student who is not enrolled sees no subject and cannot ask about it', async ({
    page,
    request,
  }) => {
    expect(subjectId).not.toBe('')
    await register(page, outsider)
    await signIn(page, outsider, password)
    await acceptConsent(page)
    // Wait for the loaded, empty list first: the heading is shown while it is still loading.
    await expect(page.getByText('Todavía no hay asignaturas')).toBeVisible()
    await expect(page.getByText(subjectName)).toHaveCount(0)

    // Client-side navigation: a reload would end the session, which lives in memory.
    await page.evaluate((path) => {
      window.history.pushState({}, '', path)
      window.dispatchEvent(new PopStateEvent('popstate'))
    }, `/subjects/${subjectId}/chat`)
    await expect(page.getByText('Asignatura no disponible')).toBeVisible()
    await expect(page.getByRole('textbox', { name: 'Pregunta' })).toHaveCount(0)

    // The server refuses the question too, whatever the interface shows.
    const login = await request.post(`${API}/auth/login`, {
      data: { email: outsider, password },
    })
    expect(login.ok()).toBe(true)
    const { access_token: bearer } = (await login.json()) as { access_token: string }
    const asked = await request.post(`${API}/chat`, {
      headers: { Authorization: `Bearer ${bearer}` },
      data: { subject_id: subjectId, message: question },
    })
    expect(asked.status()).toBe(403)
  })
})
