import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import type { components } from '../src/types/api.generated.ts'
import {
  errorBody,
  mockApi,
  signInHandlers,
  student,
  subject,
  teacher,
  type Handlers,
} from './support/mockApi.ts'

// Needs a dev server with the four build flags set (playwright.config.ts sets them for the one it
// starts); a server running without them shows no link and the test fails loudly.
type Ranking = components['schemas']['TopicRankingResponse']
type Signals = components['schemas']['LearningSignalsResponse']

const SUBJECT = subject({ name: 'Bases de Datos' })
const BASE = `/subjects/${SUBJECT.id}`
const PAGE = `${BASE}/activity/recommendations`
const AXE = join(process.cwd(), 'node_modules', 'axe-core', 'axe.min.js')
const WINDOW: Ranking['window'] = {
  start: '2026-01-05',
  end: '2026-03-29',
  granularity: 'week',
  weeks: 12,
}
const TOPIC = {
  topic_id: '11111111-1111-4111-8111-111111111111',
  title: 'Normalizacion de relaciones con un titulo bastante largo para pantallas angostas',
  document_id: '99999999-9999-4999-8999-999999999999',
  filename: 'unidad-3-formas-normales-y-dependencias-funcionales.pdf',
  start_page: 1,
  end_page: 4,
  counted_since: '2026-01-05',
}
const RANKING: Ranking = {
  window: WINDOW,
  minimum_group: 5,
  topics_defined: 2,
  topics: [{ ...TOPIC, answers: 20, also_in: [] }],
  documents_without_topics: [],
  restarted_documents: [],
}
const SIGNALS: Signals = {
  window: WINDOW,
  minimum_group: 5,
  inheritance_gap_minutes: 30,
  catalogue_version: 'v3-draft',
  topics_defined: 2,
  topics: [{ ...TOPIC, students_asked: 13, students_with_signal: 6 }],
  documents_without_topics: [],
  restarted_documents: [],
}

function handlers(reads: string[], signals: () => Signals = () => SIGNALS): Handlers {
  return {
    ...signInHandlers(teacher, [SUBJECT]),
    [`GET ${BASE}`]: () => ({ status: 200, body: SUBJECT }),
    [`GET ${BASE}/documents`]: () => ({ status: 200, body: [] }),
    [`GET ${BASE}/enrollments`]: () => ({ status: 200, body: [] }),
    [`GET ${BASE}/activity/topics`]: (request) => {
      reads.push(`topics${new URL(request.url()).search}`)
      return { status: 200, body: RANKING }
    },
    [`GET ${BASE}/activity/signals`]: (request) => {
      reads.push(`signals${new URL(request.url()).search}`)
      return { status: 200, body: signals() }
    },
  }
}

async function signIn(page: Page, email = 'tomas@example.com') {
  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill(email)
  await page.getByLabel('Contraseña').fill('a-very-long-password')
  await page.getByRole('button', { name: 'Entrar' }).click()
  await expect(page.getByRole('button', { name: 'Cerrar sesión' })).toBeVisible()
}

async function openFromSubject(page: Page) {
  await page.getByRole('link', { name: 'Bases de Datos' }).click()
  await page.getByRole('link', { name: 'Ver sugerencias para la clase' }).focus()
  await page.keyboard.press('Enter')
}

/** Violations of any impact, colour contrast included (a real browser renders it). */
async function violations(page: Page): Promise<string[]> {
  await page.addScriptTag({ path: AXE })
  return page.evaluate(async () => {
    const axe = (
      window as unknown as {
        axe: { run: () => Promise<{ violations: { id: string; impact: string }[] }> }
      }
    ).axe
    const results = await axe.run()
    return results.violations.map((v) => v.id)
  })
}

const noHorizontalScroll = (page: Page) =>
  page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)

test('a teacher reaches the suggestions by keyboard at 320 px', async ({ page }) => {
  const reads: string[] = []
  await page.setViewportSize({ width: 320, height: 800 })
  const { seen } = await mockApi(page, handlers(reads))
  await signIn(page)
  await openFromSubject(page)

  await expect(
    page.getByRole('heading', { level: 1, name: 'Sugerencias para la clase' }),
  ).toBeFocused()
  const deepen = page.getByRole('region', { name: /Para profundizar/ })
  const reinforce = page.getByRole('region', { name: /Para reforzar/ })
  await expect(deepen.getByRole('listitem')).toHaveCount(1)
  await expect(deepen.getByText('Podrías profundizar este tema.')).toBeVisible()
  await expect(deepen.getByText(/Idea de práctica, por interés/)).toBeVisible()
  await expect(reinforce.getByText(/Idea de práctica, por posible dificultad/)).toBeVisible()
  await expect(page.getByText(/Que un tema no aparezca/)).toBeVisible()
  await expect(page.getByText(/no son anónimas/)).toBeVisible()
  expect([...reads].sort()).toEqual(['signals', 'topics'])
  expect(seen.filter((r) => !r.key.startsWith('GET ')).map((r) => r.key)).toEqual([
    'POST /auth/login',
  ])
  expect(await noHorizontalScroll(page)).toBe(true)
  expect(await violations(page)).toEqual([])
})

test('different windows show no suggestion until both are read again', async ({ page }) => {
  const reads: string[] = []
  let calls = 0
  await mockApi(
    page,
    handlers(reads, () =>
      (calls += 1) === 1 ? { ...SIGNALS, window: { ...WINDOW, end: '2026-04-05' } } : SIGNALS,
    ),
  )
  await signIn(page)
  await openFromSubject(page)

  await expect(page.getByText('Los datos cambiaron entre las dos consultas.')).toBeVisible()
  await expect(page.getByText('Podrías profundizar este tema.')).toHaveCount(0)

  await page.getByRole('button', { name: 'Reintentar' }).click()

  await expect(page.getByRole('region', { name: /Para reforzar/ })).toBeVisible()
  expect(reads).toHaveLength(4)
})

test('a source that is off gives no suggestion at all', async ({ page }) => {
  const reads: string[] = []
  const stubs = handlers(reads)
  stubs[`GET ${BASE}/activity/signals`] = () => ({ status: 404, body: errorBody('NOT_FOUND') })
  await mockApi(page, stubs)
  await signIn(page)
  await openFromSubject(page)

  await expect(page.getByRole('heading', { name: 'Asignatura no encontrada' })).toBeVisible()
  await expect(page.getByText('Podrías profundizar este tema.')).toHaveCount(0)
})

test('a student has no way to the suggestions', async ({ page }) => {
  const reads: string[] = []
  await mockApi(page, { ...handlers(reads), ...signInHandlers(student, [SUBJECT]) })
  await signIn(page, 'ana@example.com')

  // The session lives in memory only: move inside the application, as a typed address would.
  await page.evaluate((path) => {
    window.history.pushState({}, '', path)
    window.dispatchEvent(new PopStateEvent('popstate'))
  }, PAGE)

  await expect(page.getByRole('heading', { name: 'Acceso no permitido' })).toBeVisible()
  expect(reads).toEqual([])
})
