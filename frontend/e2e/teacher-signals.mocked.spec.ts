import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import type { components } from '../src/types/api.generated.ts'
import { mockApi, signInHandlers, subject, teacher, type Handlers } from './support/mockApi.ts'

// Needs a dev server with the three build flags set (playwright.config.ts sets them for the one it
// starts); a server running without them shows no link and the test fails loudly.
type Signals = components['schemas']['LearningSignalsResponse']

const SUBJECT = subject({ name: 'Bases de Datos' })
const BASE = `/subjects/${SUBJECT.id}`
const AXE = join(process.cwd(), 'node_modules', 'axe-core', 'axe.min.js')

const SIGNALS: Signals = {
  window: { start: '2026-01-05', end: '2026-03-29', granularity: 'week', weeks: 12 },
  minimum_group: 5,
  inheritance_gap_minutes: 30,
  catalogue_version: 'v2-draft',
  topics_defined: 2,
  topics: [
    {
      topic_id: '11111111-1111-4111-8111-111111111111',
      title: 'Normalizacion de relaciones con un titulo bastante largo para pantallas angostas',
      document_id: '99999999-9999-4999-8999-999999999999',
      filename: 'unidad-3-formas-normales-y-dependencias-funcionales.pdf',
      start_page: 1,
      end_page: 4,
      counted_since: '2026-01-05',
      students_asked: 13,
      students_with_signal: 6,
    },
  ],
  documents_without_topics: [
    {
      document_id: '88888888-8888-4888-8888-888888888888',
      filename: 'apunte-sin-marcadores.pdf',
      reason: 'not_defined',
    },
  ],
  restarted_documents: [],
}

function handlers(reads: string[]): Handlers {
  return {
    ...signInHandlers(teacher, [SUBJECT]),
    [`GET ${BASE}`]: () => ({ status: 200, body: SUBJECT }),
    [`GET ${BASE}/documents`]: () => ({ status: 200, body: [] }),
    [`GET ${BASE}/enrollments`]: () => ({ status: 200, body: [] }),
    [`GET ${BASE}/activity/signals`]: (request) => {
      reads.push(new URL(request.url()).search)
      return { status: 200, body: SIGNALS }
    },
  }
}

async function signIn(page: Page) {
  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill('tomas@example.com')
  await page.getByLabel('Contraseña').fill('a-very-long-password')
  await page.getByRole('button', { name: 'Entrar' }).click()
  await expect(page.getByRole('button', { name: 'Cerrar sesión' })).toBeVisible()
}

/** Serious and critical violations, colour contrast included (a real browser renders it). */
async function violations(page: Page): Promise<string[]> {
  await page.addScriptTag({ path: AXE })
  return page.evaluate(async () => {
    const axe = (
      window as unknown as {
        axe: { run: () => Promise<{ violations: { id: string; impact: string }[] }> }
      }
    ).axe
    const results = await axe.run()
    return results.violations
      .filter((v) => v.impact === 'serious' || v.impact === 'critical')
      .map((v) => v.id)
  })
}

const noHorizontalScroll = (page: Page) =>
  page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)

test('a teacher reaches the topics worth reviewing by keyboard at 320 px', async ({ page }) => {
  const reads: string[] = []
  await page.setViewportSize({ width: 320, height: 800 })
  await mockApi(page, handlers(reads))
  await signIn(page)
  await page.getByRole('link', { name: 'Bases de Datos' }).click()

  await page.getByRole('link', { name: 'Ver temas para revisar' }).focus()
  expect(reads).toEqual([])
  await page.keyboard.press('Enter')

  await expect(page.getByRole('heading', { level: 1, name: 'Temas para revisar' })).toBeFocused()
  const table = page.getByRole('table')
  await expect(table.getByRole('row')).toHaveCount(2)
  await expect(table.getByRole('cell')).toHaveText(['13', '6'])
  await expect(page.getByText('La lista es incompleta.')).toBeVisible()
  await expect(page.getByText(/No son evidencia/)).toBeVisible()
  await expect(page.getByText(/no son anónimas/)).toBeVisible()
  expect(reads).toEqual([''])
  expect(await noHorizontalScroll(page)).toBe(true)
  expect(await violations(page)).toEqual([])
})
