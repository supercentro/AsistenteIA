import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import { mockApi, signInHandlers, student, subject } from './support/mockApi.ts'

// Needs a dev server with the three practice switches on (playwright.config.ts sets them).
const SUBJECT = subject({ name: 'Bases de Datos' })
const DOCUMENT = '99999999-9999-4999-8999-999999999999'
const BASE = `/subjects/${SUBJECT.id}`
const AXE = join(process.cwd(), 'node_modules', 'axe-core', 'axe.min.js')

const attemptId = (number: number) => `aaaaaaaa-aaaa-4aaa-8aaa-00000000000${number}`
const summary = (number: number, correct: number) => ({
  id: attemptId(number),
  document_id: DOCUMENT,
  filename: 'apunte.pdf',
  created_at: `2026-12-1${number}T10:00:00Z`,
  answered: 1,
  correct,
  percent: correct * 100,
})
const detail = (number: number, correct: number) => ({
  ...summary(number, correct),
  answers: [
    {
      question_id: 'bbbbbbbb-bbbb-4bbb-8bbb-000000000001',
      revision: 1,
      selected_option: correct ? 0 : 1,
      is_correct: correct === 1,
      topic: { title: 'Normalización', start_page: 2, end_page: 4 },
      question: null,
    },
  ],
})

async function serious(page: Page) {
  await page.addScriptTag({ path: AXE })
  return page.evaluate(async () => {
    const axe = (window as unknown as { axe: typeof import('axe-core') }).axe
    const result = await axe.run(document)
    return result.violations
      .filter((v) => v.impact === 'serious' || v.impact === 'critical')
      .map((v) => v.id)
  })
}

const width = (page: Page) => page.evaluate(() => document.documentElement.scrollWidth)

test('a student saves a practice, compares two and deletes one on a narrow screen', async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 800 })
  let attempts = [summary(1, 0)]
  const saved: unknown[] = []
  await mockApi(page, {
    ...signInHandlers(student, [SUBJECT]),
    'GET /conversations': () => ({ status: 200, body: [] }),
    [`GET ${BASE}/practice`]: () => ({
      status: 200,
      body: { items: [{ document_id: DOCUMENT, filename: 'apunte.pdf', question_count: 1 }] },
    }),
    [`GET ${BASE}/practice/${DOCUMENT}`]: () => ({
      status: 200,
      body: {
        filename: 'apunte.pdf',
        items: [
          {
            id: 'bbbbbbbb-bbbb-4bbb-8bbb-000000000001',
            revision: 1,
            text: '¿Qué garantiza la 3FN?',
            options: ['Sin dependencias transitivas', 'Sin filas', 'Sin claves', 'Sin columnas'],
            correct_option: 0,
            explanation: 'Los atributos no clave dependen solo de la clave.',
            topic: { title: 'Normalización', start_page: 2, end_page: 4 },
            sources: [{ page_number: 2, snippet: 'La tercera forma normal.' }],
          },
        ],
      },
    }),
    [`POST ${BASE}/practice/${DOCUMENT}/attempts`]: () => {
      saved.push(true)
      attempts = [summary(2, 1), ...attempts]
      return {
        status: 201,
        body: { attempt: summary(2, 1), skipped: 0, removed_oldest: false },
      }
    },
    [`GET ${BASE}/practice-history`]: () => ({
      status: 200,
      body: { items: attempts, total: attempts.length },
    }),
    [`GET ${BASE}/practice-progress`]: () => ({
      status: 200,
      body: {
        attempts: attempts.length,
        subject: { answered: 1, correct: 1, percent: 100 },
        topics: [
          {
            document_id: DOCUMENT,
            filename: 'apunte.pdf',
            title: 'Normalización',
            answered: 1,
            correct: 1,
            percent: 100,
            suggestion: 'none',
            few: true,
          },
        ],
      },
    }),
    [`GET ${BASE}/practice-history/${attemptId(1)}`]: () => ({ status: 200, body: detail(1, 0) }),
    [`GET ${BASE}/practice-history/${attemptId(2)}`]: () => ({ status: 200, body: detail(2, 1) }),
    [`DELETE ${BASE}/practice-history/${attemptId(1)}`]: () => {
      attempts = attempts.filter((item) => item.id !== attemptId(1))
      return { status: 204, body: null }
    },
  })

  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill('ana@example.com')
  await page.getByLabel('Contraseña').fill('a-very-long-password')
  await page.getByRole('button', { name: 'Entrar' }).click()
  await page.getByRole('link', { name: 'Practicar con preguntas de Bases de Datos' }).click()
  await page.getByRole('link', { name: 'Practicar con apunte.pdf' }).click()

  await page.getByRole('radio', { name: 'Sin dependencias transitivas' }).check()
  await page.getByRole('button', { name: 'Comprobar' }).press('Enter')
  await expect(page.getByRole('heading', { name: 'Resumen de esta práctica' })).toBeFocused()
  expect(saved).toHaveLength(0)
  // Saving is reachable and done with the keyboard.
  await page.getByRole('button', { name: 'Guardar esta práctica' }).press('Enter')
  await expect(page.getByText('Práctica guardada: 1 de 1 correctas (100 %).')).toBeVisible()
  expect(saved).toHaveLength(1)
  expect(await width(page)).toBeLessThanOrEqual(320)

  await page.getByRole('link', { name: 'Ver la práctica guardada' }).click()
  const total = page.getByRole('region', { name: 'Acumulado de las prácticas guardadas' })
  await expect(total.getByText('1 de 1 preguntas distintas correctas (100 %)')).toBeVisible()
  await page.getByRole('checkbox').first().check()
  await page.getByRole('checkbox').nth(1).check()
  const comparison = page.getByRole('region', { name: 'Comparación de dos intentos' })
  await expect(comparison.getByText(/Pasaron de incorrectas a correctas: 1\./)).toBeVisible()
  expect(await width(page)).toBeLessThanOrEqual(320)
  expect(await serious(page)).toEqual([])

  await page
    .getByRole('button', { name: /^Borrar el intento del/ })
    .last()
    .click()
  await page.getByRole('button', { name: 'Sí, borrar' }).click()
  await expect(page.getByText('Se borró la práctica guardada.')).toBeVisible()
  await expect(page.getByRole('checkbox')).toHaveCount(1)
})
