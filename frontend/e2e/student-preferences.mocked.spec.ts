import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import { mockApi, signInHandlers, student, subject, type Handlers } from './support/mockApi.ts'
import { openMenu } from './support/shell.ts'

const AXE = join(process.cwd(), 'node_modules', 'axe-core', 'axe.min.js')

// Spanish copy lives in src/lib/strings.es.ts; the texts used here are the visible labels.
const SUBJECT = subject({ name: 'Biologia General' })
const BASE = `/subjects/${SUBJECT.id}`

interface Stored {
  answer_length: 'brief' | 'detailed' | null
  explanation_style: 'step_by_step' | 'with_examples' | null
}

function preferencesApi(state: {
  stored: Stored
  writes: unknown[]
  deletions: number
  all: number
}) {
  const body = () => ({
    subject_id: SUBJECT.id,
    ...state.stored,
    updated_at:
      state.stored.answer_length || state.stored.explanation_style ? '2026-12-03T10:00:00Z' : null,
  })
  const handlers: Handlers = {
    ...signInHandlers(student, [SUBJECT]),
    [`GET ${BASE}`]: () => ({ status: 200, body: SUBJECT }),
    'GET /conversations': () => ({ status: 200, body: [] }),
    [`GET ${BASE}/preferences`]: () => ({ status: 200, body: body() }),
    [`PUT ${BASE}/preferences`]: (request) => {
      const sent = JSON.parse(request.postData() ?? '{}') as Stored
      state.writes.push(sent)
      state.stored = {
        answer_length: sent.answer_length ?? null,
        explanation_style: sent.explanation_style ?? null,
      }
      return { status: 200, body: body() }
    },
    [`DELETE ${BASE}/preferences`]: () => {
      state.deletions += 1
      state.stored = { answer_length: null, explanation_style: null }
      return { status: 204 }
    },
    'DELETE /users/me/preferences': () => {
      state.all += 1
      state.stored = { answer_length: null, explanation_style: null }
      return { status: 204 }
    },
  }
  return handlers
}

async function signInToChat(page: Page) {
  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill('ana@example.com')
  await page.getByLabel('Contraseña').fill('a-very-long-password')
  await page.getByRole('button', { name: 'Entrar' }).click()
  await page.getByRole('link', { name: 'Preguntar sobre Biologia General' }).click()
  await expect(page.getByRole('heading', { level: 1, name: 'Biologia General' })).toBeVisible()
}

async function expectNoSeriousViolations(page: Page) {
  await page.addScriptTag({ path: AXE })
  const serious = await page.evaluate(async () => {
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
  expect(serious).toEqual([])
}

test('a student chooses, saves with the notice and removes by keyboard at 320 px', async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 800 })
  const state = {
    stored: { answer_length: null, explanation_style: null } as Stored,
    writes: [] as unknown[],
    deletions: 0,
    all: 0,
  }
  await mockApi(page, preferencesApi(state))
  await signInToChat(page)

  const panel = page.getByRole('region', { name: 'Cómo prefiere que le expliquen' })
  await expect(panel).toBeVisible()
  // The panel arrives collapsed: open it with the keyboard.
  await panel.locator('summary').focus()
  await page.keyboard.press('Enter')
  const length = panel.getByRole('group', { name: 'Largo de la respuesta' })
  await expect(length.getByRole('radio', { name: 'Sin preferencia' })).toBeChecked()
  expect(state.writes).toEqual([])

  // The notice is visible before the student confirms.
  await expect(panel.getByText(/Se envían a Gemini/)).toBeVisible()

  // Keyboard only: focus the first radio of the first question, move, tab to the next question.
  await length.getByRole('radio', { name: 'Sin preferencia' }).focus()
  await page.keyboard.press('ArrowDown')
  await expect(length.getByRole('radio', { name: 'Breve' })).toBeChecked()
  await page.keyboard.press('Tab')
  await page.keyboard.press('ArrowDown')
  await expect(
    panel.getByRole('group', { name: 'Estilo de la explicación' }).getByRole('radio', {
      name: 'Paso a paso',
    }),
  ).toBeChecked()
  await page.keyboard.press('Tab')
  const save = panel.getByRole('button', { name: 'Guardar preferencias' })
  await expect(save).toBeFocused()
  await page.keyboard.press('Enter')

  await expect(panel.getByText(/Se guardaron sus preferencias: Breve, Paso a paso/)).toBeVisible()
  expect(state.writes).toEqual([{ answer_length: 'brief', explanation_style: 'step_by_step' }])

  // No horizontal scrolling at 320 px.
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  )
  expect(overflow).toBeLessThanOrEqual(0)
  await expectNoSeriousViolations(page)

  await panel.getByRole('button', { name: 'Quitar mis preferencias de esta asignatura' }).click()
  await expect(panel.getByText(/Se quitaron sus preferencias/)).toBeVisible()
  expect(state.deletions).toBe(1)
  await expect(length.getByRole('radio', { name: 'Sin preferencia' })).toBeChecked()

  // Nothing about the choices stays in the browser.
  const stored = await page.evaluate(() => JSON.stringify({ ...localStorage, ...sessionStorage }))
  expect(stored).not.toMatch(/brief|step_by_step/)
})

test('a student deletes all preferences from the account page by keyboard', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 800 })
  const state = {
    stored: { answer_length: 'brief', explanation_style: null } as Stored,
    writes: [] as unknown[],
    deletions: 0,
    all: 0,
  }
  await mockApi(page, preferencesApi(state))
  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill('ana@example.com')
  await page.getByLabel('Contraseña').fill('a-very-long-password')
  await page.getByRole('button', { name: 'Entrar' }).click()
  await openMenu(page)
  await page.getByRole('link', { name: 'Mi cuenta' }).click()

  const action = page.getByRole('button', { name: 'Borrar todas mis preferencias' })
  await action.focus()
  await page.keyboard.press('Enter')
  await expect(
    page.getByText('¿Borrar las preferencias de explicación de todas las asignaturas?'),
  ).toBeVisible()
  await expectNoSeriousViolations(page)
  await page.getByRole('button', { name: 'Borrar mis preferencias' }).click()

  await expect(page.getByText(/Se borraron las preferencias de explicación/)).toBeVisible()
  expect(state.all).toBe(1)
})
