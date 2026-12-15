import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { mockApi, signInHandlers, student, subject } from './support/mockApi.ts'

// Needs a dev server with both practice switches on (playwright.config.ts sets them).
const SUBJECT = subject({ name: 'Bases de Datos' })
const DOCUMENT = '99999999-9999-4999-8999-999999999999'
const BASE = `/subjects/${SUBJECT.id}/practice`
const AXE = join(process.cwd(), 'node_modules', 'axe-core', 'axe.min.js')

const question = (id: string, text: string) => ({
  id,
  text,
  options: ['Sin dependencias transitivas', 'Sin filas', 'Sin claves', 'Sin columnas'],
  revision: 1,
  correct_option: 0,
  explanation: 'Los atributos no clave dependen solo de la clave.',
  topic: { title: 'Normalización', start_page: 2, end_page: 4 },
  sources: [{ page_number: 2, snippet: `La tercera forma normal elimina dependencias (${id}).` }],
})

test('a student practises on a narrow screen and nothing is sent', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 800 })
  await mockApi(page, {
    ...signInHandlers(student, [SUBJECT]),
    'GET /conversations': () => ({ status: 200, body: [] }),
    [`GET ${BASE}`]: () => ({
      status: 200,
      body: { items: [{ document_id: DOCUMENT, filename: 'apunte.pdf', question_count: 3 }] },
    }),
    [`GET /subjects/${SUBJECT.id}/practice-history`]: () => ({
      status: 200,
      body: { items: [], total: 0 },
    }),
    [`GET ${BASE}/${DOCUMENT}`]: () => ({
      status: 200,
      body: {
        filename: 'apunte.pdf',
        items: ['1', '2', '3'].map((id) => question(id, `¿Qué garantiza la 3FN? (${id})`)),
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
  await page.getByRole('link', { name: 'Practicar con preguntas de Bases de Datos' }).click()
  await page.getByRole('link', { name: 'Practicar con apunte.pdf' }).click()
  await expect(page.getByRole('heading', { name: 'Pregunta 1 de 3' })).toBeVisible()
  const before = sent.length
  const stored = () =>
    page.evaluate(() =>
      JSON.stringify([{ ...localStorage }, { ...sessionStorage }, document.cookie]),
    )
  const storedBefore = await stored()

  for (const [number, option] of [
    [1, 'Sin filas'],
    [2, 'Sin claves'],
    [3, 'Sin dependencias transitivas'],
  ] as const) {
    await page.getByRole('radio', { name: option }).check()
    if (number < 3) await page.getByRole('button', { name: 'Comprobar' }).click()
    else {
      // Enter twice on the last question: the second one must not restart the practice.
      await page.getByRole('button', { name: 'Comprobar' }).press('Enter')
      await expect(page.getByRole('heading', { name: 'Resumen de esta práctica' })).toBeFocused()
      await page.keyboard.press('Enter')
    }
    if (number < 3) await page.getByRole('button', { name: 'Siguiente pregunta' }).click()
  }

  const summary = page.getByRole('region', { name: 'Resumen de esta práctica' })
  await expect(summary.getByText('Aciertos: 33 %')).toBeVisible()
  await expect(summary.getByText('Conviene reforzarlo según esta práctica.')).toBeVisible()
  await expect(summary.getByText(/dependencias \(2\)/)).toBeVisible()
  // Only the count of kept attempts is read, to warn before the limit; nothing is written.
  expect(sent.slice(before)).toEqual([
    expect.stringMatching(/^GET .*\/practice-history\?.*document_id=/),
  ])

  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320)
  expect(await stored()).toBe(storedBefore)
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
