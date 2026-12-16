import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { mockApi, signInHandlers, student, subject } from './support/mockApi.ts'

// Needs a dev server with the five practice and progress switches on (playwright.config.ts sets them).
const SUBJECT = subject({ name: 'Bases de Datos' })
const DOCUMENT = '99999999-9999-4999-8999-999999999999'
const OTHER = '88888888-8888-4888-8888-888888888888'
const AXE = join(process.cwd(), 'node_modules', 'axe-core', 'axe.min.js')

test('a student reads what to practise next on a narrow screen, reading only', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 800 })
  await mockApi(page, {
    ...signInHandlers(student, [SUBJECT]),
    'GET /conversations': () => ({ status: 200, body: [] }),
    [`GET /subjects/${SUBJECT.id}/practice-history`]: () => ({
      status: 200,
      body: {
        items: [
          {
            id: '00000000-0000-4000-8000-00000000f003',
            document_id: DOCUMENT,
            filename: 'apunte.pdf',
            created_at: '2026-12-13T10:00:00Z',
            answered: 3,
            correct: 1,
            percent: 33,
          },
        ],
        total: 1,
      },
    }),
    [`GET /subjects/${SUBJECT.id}/practice-progress`]: () => ({
      status: 200,
      body: {
        attempts: 1,
        subject: { answered: 3, correct: 1, percent: 33 },
        topics: [
          {
            document_id: DOCUMENT,
            filename: 'apunte.pdf',
            title: 'Normalización',
            answered: 3,
            correct: 1,
            percent: 33,
            suggestion: 'reinforce',
            few: false,
          },
        ],
      },
    }),
    [`GET /subjects/${SUBJECT.id}/practice-recommendations`]: () => ({
      status: 200,
      body: {
        attempts: 1,
        total: 2,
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
          {
            kind: 'start',
            document_id: OTHER,
            filename: 'guia.pdf',
            title: null,
            answered: 0,
            correct: null,
            published: 6,
            few: false,
          },
        ],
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
  await page.getByRole('link', { name: 'Práctica guardada de Bases de Datos' }).click()

  const panel = page.getByRole('region', { name: 'Qué practicar ahora' })
  await expect(panel).toBeVisible()
  await expect(
    panel.getByText(
      'Reforzar «Normalización» de apunte.pdf: 2 de 3 preguntas distintas están mal en su última respuesta.',
    ),
  ).toBeVisible()
  await expect(
    panel.getByText('Empezar guia.pdf: tiene 6 preguntas publicadas y no guardó respuestas.'),
  ).toBeVisible()
  await expect(panel.getByText('Se muestran 2 de 2 sugerencias.')).toHaveCount(0)
  await expect(panel.getByRole('link', { name: 'Practicar guia.pdf' })).toHaveAttribute(
    'href',
    `/subjects/${SUBJECT.id}/practice/${OTHER}`,
  )

  // Keyboard: the links of the panel are reachable and show where the focus is.
  await panel.getByRole('link', { name: 'Practicar apunte.pdf' }).focus()
  await expect(panel.getByRole('link', { name: 'Practicar apunte.pdf' })).toBeFocused()

  // It fits the screen: no horizontal scrolling of the page.
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320)
  // Reading only: nothing else than GET requests, and nothing is kept in the browser.
  expect(sent.filter((line) => !line.startsWith('GET '))).toEqual(
    sent.filter((line) => line.includes('/auth/login')),
  )
  expect(
    await page.evaluate(() => JSON.stringify([{ ...localStorage }, { ...sessionStorage }])),
  ).not.toMatch(/Normalización|reinforce|apunte/)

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
