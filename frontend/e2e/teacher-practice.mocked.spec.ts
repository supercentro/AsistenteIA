import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import type { components } from '../src/types/api.generated.ts'
import { mockApi, signInHandlers, subject, teacher, type Handlers } from './support/mockApi.ts'

// Needs a dev server with VITE_PRACTICE_QUESTIONS_ENABLED=true (playwright.config.ts sets it).
type Question = components['schemas']['PracticeQuestionView']
type Edit = components['schemas']['PracticeQuestionEdit']

const SUBJECT = subject({ name: 'Bases de Datos' })
const DOCUMENT = '99999999-9999-4999-8999-999999999999'
const BASE = `/subjects/${SUBJECT.id}`
const BANK = `${BASE}/documents/${DOCUMENT}/practice-questions`
const QUESTION_ID = '11111111-1111-4111-8111-111111111111'
const AXE = join(process.cwd(), 'node_modules', 'axe-core', 'axe.min.js')

const QUESTION: Question = {
  id: QUESTION_ID,
  document_id: DOCUMENT,
  state: 'draft',
  text: '¿Qué garantiza la tercera forma normal en una relación con dependencias funcionales?',
  options: ['Sin dependencias transitivas', 'Sin filas', 'Sin claves', 'Sin columnas'],
  correct_option: 0,
  explanation: 'Los atributos no clave dependen solo de la clave.',
  revision: 1,
  topic: null,
  sources: [{ page_number: 2, snippet: 'La tercera forma normal elimina dependencias.' }],
  created_at: '2026-12-13T10:00:00Z',
  updated_at: '2026-12-13T10:00:00Z',
}

function handlers(bank: { items: Question[] }): Handlers {
  const change = (patch: Partial<Question>) => {
    const current = bank.items[0] as Question
    bank.items = [{ ...current, ...patch, revision: current.revision + 1 }]
    return { status: 200, body: bank.items[0] }
  }
  return {
    ...signInHandlers(teacher, [SUBJECT]),
    [`GET ${BASE}/documents`]: () => ({ status: 200, body: [] }),
    [`GET ${BANK}`]: () => ({ status: 200, body: { items: bank.items, topics: [] } }),
    [`POST ${BANK}`]: () => {
      bank.items = [QUESTION]
      return { status: 201, body: { items: [QUESTION], discarded: 0, duplicates: 2 } }
    },
    [`PUT ${BASE}/practice-questions/${QUESTION_ID}`]: (request) =>
      change({ ...(request.postDataJSON() as Edit), state: 'draft' }),
    [`POST ${BASE}/practice-questions/${QUESTION_ID}/publish`]: () =>
      change({ state: 'published' }),
  }
}

async function signIn(page: Page) {
  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill('tomas@example.com')
  await page.getByLabel('Contraseña').fill('a-very-long-password')
  await page.getByRole('button', { name: 'Entrar' }).click()
  await expect(page.getByRole('button', { name: 'Cerrar sesión' })).toBeVisible()
}

async function violations(page: Page): Promise<string[]> {
  await page.addScriptTag({ path: AXE })
  return page.evaluate(async () => {
    const axe = (window as unknown as { axe: typeof import('axe-core') }).axe
    const result = await axe.run(document)
    return result.violations
      .filter((v) => v.impact === 'serious' || v.impact === 'critical')
      .map((v) => v.id)
  })
}

test('a teacher generates, publishes and edits a question on a narrow screen', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 800 })
  await mockApi(page, handlers({ items: [] }))
  await signIn(page)
  await page.evaluate((target) => {
    window.history.pushState({}, '', target)
    window.dispatchEvent(new PopStateEvent('popstate'))
  }, `${BASE}/documents/${DOCUMENT}/practice`)

  await page.getByRole('button', { name: 'Generar borradores' }).click()
  await expect(page.getByText(/ya estaban en el banco: 2\./)).toBeVisible()
  await expect(page.getByText('Borrador', { exact: true })).toBeVisible()

  await page.getByRole('button', { name: 'Publicar la pregunta 1' }).click()
  await expect(page.getByText('Publicada', { exact: true })).toBeVisible()

  await page.getByRole('button', { name: 'Editar la pregunta 1' }).click()
  await page.getByLabel('Enunciado').fill('Enunciado revisado')
  await page.getByRole('button', { name: 'Guardar cambios' }).click()
  await expect(page.getByText('Enunciado revisado')).toBeVisible()
  await expect(page.getByText('Borrador', { exact: true })).toBeVisible()

  expect(await violations(page)).toEqual([])
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  )
  expect(overflow).toBeLessThanOrEqual(0)
})
