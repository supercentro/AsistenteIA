import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { mockApi, signInHandlers, student, subject } from './support/mockApi.ts'

// Needs a dev server with the four practice switches on (playwright.config.ts sets them).
const SUBJECT = subject({ name: 'Bases de Datos' })
const DOCUMENT = '99999999-9999-4999-8999-999999999999'
const AXE = join(process.cwd(), 'node_modules', 'axe-core', 'axe.min.js')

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

test('a student reads the progress of their practice on a narrow screen, reading only', async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 800 })
  await mockApi(page, {
    ...signInHandlers(student, [SUBJECT]),
    'GET /conversations': () => ({ status: 200, body: [] }),
    'GET /users/me/practice-overview': () => ({
      status: 200,
      body: {
        items: [
          {
            subject_id: SUBJECT.id,
            subject_name: SUBJECT.name,
            attempts: 3,
            last_practised_at: '2026-12-13T10:00:00Z',
            answered: 6,
            correct: 4,
            percent: 67,
          },
        ],
        total: 1,
      },
    }),
    [`GET /subjects/${SUBJECT.id}/practice-history`]: () => ({
      status: 200,
      body: {
        items: [
          {
            id: '00000000-0000-4000-8000-00000000f003',
            document_id: DOCUMENT,
            filename: 'apunte.pdf',
            created_at: '2026-12-13T10:00:00Z',
            answered: 2,
            correct: 2,
            percent: 100,
          },
        ],
        total: 1,
      },
    }),
    [`GET /subjects/${SUBJECT.id}/practice-progress`]: () => ({
      status: 200,
      body: {
        attempts: 3,
        subject: { answered: 6, correct: 4, percent: 67 },
        topics: [
          {
            document_id: DOCUMENT,
            filename: 'apunte.pdf',
            title: 'Normalización',
            answered: 6,
            correct: 4,
            percent: 67,
            suggestion: 'none',
            few: false,
          },
        ],
      },
    }),
    [`GET /subjects/${SUBJECT.id}/practice-evolution/${DOCUMENT}`]: () => ({
      status: 200,
      body: {
        document_id: DOCUMENT,
        filename: 'apunte.pdf',
        points: [point(1, 0, 0, 2), point(2, 1, 1, 4), point(3, 2, 4, 6)],
        change_points: 67,
        coverage: { answered: 4, published: 10 },
      },
    }),
  })
  const sent: string[] = []
  page.on('request', (request) => {
    if (request.url().includes('/api/v1/')) sent.push(`${request.method()} ${request.url()}`)
  })

  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill('ana@example.com')
  await page.getByLabel('Contraseña').fill('a-very-long-password')
  await page.getByRole('button', { name: 'Entrar' }).click()

  await page.getByRole('link', { name: 'Mi progreso' }).click()
  await expect(page.getByRole('heading', { name: 'Mi progreso' })).toBeVisible()
  await expect(
    page.getByText('Acumulado: 4 de 6 preguntas distintas correctas (67 %)'),
  ).toBeVisible()
  await page.getByRole('link', { name: 'Práctica guardada de Bases de Datos' }).click()
  await page.getByRole('link', { name: 'Ver la evolución de apunte.pdf' }).click()

  await expect(page.getByRole('heading', { name: 'Evolución de apunte.pdf' })).toBeFocused()
  await expect(page.getByRole('img', { name: /Gráfico de 3 intentos guardados/ })).toBeVisible()
  const table = page.getByRole('table', { name: 'Datos del gráfico' })
  await expect(table.getByRole('row')).toHaveCount(4)
  await expect(page.getByText(/Diferencia del acumulado.*\+67 puntos porcentuales/)).toBeVisible()
  await expect(
    page.getByText('Preguntas publicadas respondidas con su redacción actual: 4 de 10.'),
  ).toBeVisible()

  // The chart and the table fit the screen: no horizontal scrolling of the page.
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320)
  // Reading only: nothing else than GET requests, and nothing is kept in the browser.
  expect(sent.filter((line) => !line.startsWith('GET '))).toEqual(
    sent.filter((line) => line.includes('/auth/login')),
  )
  expect(
    await page.evaluate(() => JSON.stringify([{ ...localStorage }, { ...sessionStorage }])),
  ).not.toMatch(/percent|cumulative/)

  await page.addScriptTag({ path: AXE })
  const serious = await page.evaluate(async () => {
    const axe = (window as unknown as { axe: typeof import('axe-core') }).axe
    const result = await axe.run(document)
    return result.violations
      .filter((v) => v.impact === 'serious' || v.impact === 'critical')
      .map((v) => v.id)
  })
  expect(serious).toEqual([])
})
