import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import {
  errorBody,
  mockApi,
  signInHandlers,
  student,
  subject,
  teacher,
  unconsentedStudent,
} from './support/mockApi.ts'
import { admin, goInApp, signIn as signInAs, SCREENS } from './support/screens.ts'
import { usage } from '../src/tests/usage.ts'
import { openMenu } from './support/shell.ts'

// Layout rules of the screens that jsdom cannot prove (changes ui-minimalist-redesign and
// redesign-interface-themes-and-navigation).
const WIDTHS = [320, 360, 768, 1280, 1920, 2560]
const LONG = 'Biologia' + 'muylarga'.repeat(12)
const SUBJECT = subject({ name: LONG, description: LONG })
const BASE = `/subjects/${SUBJECT.id}`
const WHEN = '2026-11-20T10:00:00Z'
const PREVIEW = `Que es ${LONG}`

const chatHandlers = {
  ...signInHandlers(student, [SUBJECT]),
  [`GET ${BASE}`]: () => ({ status: 200, body: SUBJECT }),
  [`GET ${BASE}/preferences`]: () => ({
    status: 200,
    body: {
      subject_id: SUBJECT.id,
      answer_length: null,
      explanation_style: null,
      updated_at: null,
    },
  }),
  'GET /conversations': () => ({
    status: 200,
    body: [{ id: 'c1', subject_id: SUBJECT.id, created_at: WHEN, last_message_preview: PREVIEW }],
  }),
  'GET /conversations/c1/messages': () => ({
    status: 200,
    body: [
      { id: 'u1', role: 'user', content: PREVIEW, created_at: WHEN, sources: [] },
      {
        id: 'a1',
        role: 'assistant',
        content: `Respuesta ${LONG} [1].`,
        created_at: WHEN,
        attribution: 'cited',
        sources: [
          {
            chunk_id: 'k',
            document_id: 'd',
            filename: `${LONG}.pdf`,
            page_number: 3,
            rank: 1,
            snippet: LONG,
          },
        ],
      },
    ],
  }),
}

/** No horizontal page scroll, nothing outside the viewport and 44 px targets, at every width. */
async function expectLayout(page: Page) {
  for (const width of WIDTHS) {
    await page.setViewportSize({ width, height: 800 })
    const problems = await page.evaluate(() => {
      const limit = document.documentElement.clientWidth
      const found: string[] = []
      if (document.documentElement.scrollWidth > limit) found.push('horizontal scroll')
      const name = (element: Element) =>
        `${element.tagName.toLowerCase()} "${(element.textContent ?? '').trim().slice(0, 40)}"`
      for (const element of Array.from(document.querySelectorAll('body *'))) {
        // A table wider than its column is reached by scrolling its own region.
        if (element.closest('.overflow-x-auto')) continue
        const box = element.getBoundingClientRect()
        if (box.width > 0 && (box.right > limit + 1 || box.left < -1)) {
          found.push(`outside: ${name(element)}`)
        }
      }
      // Links inside running text are excepted by the requirement.
      const targets = document.querySelectorAll(
        'button, summary, textarea, select, input:not([type=radio]):not([type=checkbox]), nav a, a:not(p a), a.min-h-11, label:has(input[type=checkbox]), label:has(input[type=radio])',
      )
      for (const element of Array.from(targets)) {
        const box = element.getBoundingClientRect()
        if (box.height > 0 && box.height < 43.5) {
          found.push(`small (${box.height}): ${name(element)}`)
        }
      }
      return found
    })
    expect(problems, `at ${width} px`).toEqual([])
    // Signed-in screens use the width of large monitors: no fixed limit leaves it empty.
    if (width >= 1920 && (await page.getByRole('navigation').count()) > 0) {
      const used = await page.evaluate(
        () => document.querySelector('main > *')?.getBoundingClientRect().width ?? 0,
      )
      expect(used, `content width at ${width} px`).toBeGreaterThan(width - 360)
    }
  }
  await page.setViewportSize({ width: 1280, height: 800 })
}

async function signIn(page: Page) {
  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill('ana@example.com')
  await page.getByLabel('Contraseña').fill('a-very-long-password')
  await page.getByRole('button', { name: 'Entrar' }).click()
}

async function openChat(page: Page) {
  await mockApi(page, chatHandlers)
  await signIn(page)
  await page.getByRole('link', { name: `Preguntar sobre ${LONG}` }).click()
  await expect(page.getByRole('heading', { level: 1, name: LONG })).toBeVisible()
}

for (const path of ['login', 'register', 'privacy']) {
  test(`${path} fits every reference width`, async ({ page }) => {
    await mockApi(page, {})
    await page.goto(`/${path}`)
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await expectLayout(page)
  })
}

test('the consent screen fits every reference width', async ({ page }) => {
  await mockApi(page, signInHandlers(unconsentedStudent, [SUBJECT]))
  await signIn(page)
  await expect(page.getByRole('checkbox')).toBeVisible()
  await expectLayout(page)
})

test('the subject list fits every reference width and has no primary action', async ({ page }) => {
  await mockApi(page, signInHandlers(student, [SUBJECT]))
  await signIn(page)
  await expect(page.getByRole('link', { name: `Preguntar sobre ${LONG}` })).toBeVisible()
  await expect(page.locator('button.bg-accent, a.bg-accent')).toHaveCount(0)
  await expectLayout(page)
})

test('the chat fits every reference width with everything opened', async ({ page }) => {
  await openChat(page)
  await page.getByRole('button', { name: PREVIEW, exact: true }).click()
  // A cited fragment is already open in the source panel.
  await expect(page.getByText(LONG, { exact: true }).last()).toBeVisible()
  await page.getByText('Cómo prefiere que le expliquen').click()
  await expect(page.getByRole('button', { name: 'Guardar preferencias' })).toBeVisible()
  await expect(page.locator('button.bg-accent:visible')).toHaveCount(1)
  await expectLayout(page)
})

test('on a narrow screen the conversations open with the keyboard and close on choosing', async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 800 })
  await openChat(page)
  const toggle = page.getByRole('button', { name: 'Mostrar u ocultar conversaciones' })
  const conversation = page.getByRole('button', { name: PREVIEW, exact: true })
  await expect(conversation).toBeHidden()

  await toggle.focus()
  await page.keyboard.press('Enter')
  await expect(toggle).toHaveAttribute('aria-expanded', 'true')
  await expect(toggle).toBeFocused()
  await page.keyboard.press('Tab')
  await page.keyboard.press('Tab')
  await expect(conversation).toBeFocused()
  await page.keyboard.press('Enter')

  await expect(conversation).toBeHidden()
  await expect(toggle).toBeFocused()
  await expect(page.getByText(`Respuesta ${LONG} [1].`)).toBeVisible()

  await page.setViewportSize({ width: 1280, height: 800 })
  await expect(toggle).toBeHidden()
  await expect(conversation).toBeVisible()
})

test('the name of a subject is shown as a title to its teacher', async ({ page }) => {
  await mockApi(page, signInHandlers(teacher, [subject()]))
  await signIn(page)

  await expect(page.getByRole('link', { name: 'Algebra' })).toHaveCSS('font-size', '18px')
})

test('the open conversation list and its confirmation fit the narrowest width', async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 800 })
  await openChat(page)
  await page.getByRole('button', { name: 'Mostrar u ocultar conversaciones' }).click()
  await page.getByRole('button', { name: /^Eliminar la conversación/ }).click()
  await expect(page.getByRole('button', { name: 'Cancelar' })).toBeVisible()
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  )
  expect(overflow).toBeLessThanOrEqual(0)
})

test('a failed conversation list is visible with its retry on a narrow screen', async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 800 })
  await mockApi(page, {
    ...chatHandlers,
    'GET /conversations': () => ({ status: 400, body: errorBody('BAD_REQUEST') }),
  })
  await signIn(page)
  await page.getByRole('link', { name: `Preguntar sobre ${LONG}` }).click()

  await expect(page.getByRole('button', { name: 'Reintentar' })).toBeVisible()
})

test('narrowing the window does not hide the conversation that has the focus', async ({ page }) => {
  await openChat(page)
  const remove = page.getByRole('button', { name: /^Eliminar la conversación/ })
  await remove.focus()

  await page.setViewportSize({ width: 360, height: 800 })

  await expect(remove).toBeVisible()
  await expect(remove).toBeFocused()
})

test('a deletion that ends with the list collapsed leaves the focus on its heading', async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 800 })
  const row = (id: string, preview: string) => ({
    id,
    subject_id: SUBJECT.id,
    created_at: WHEN,
    last_message_preview: preview,
  })
  let rows = [row('c1', PREVIEW), row('c2', 'Otra pregunta')]
  let answer = () => {}
  const released = new Promise<void>((resolve) => {
    answer = resolve
  })
  await mockApi(page, {
    ...chatHandlers,
    'GET /conversations': () => ({ status: 200, body: rows }),
  })
  // Registered last, so it wins: the test decides when the deletion is answered.
  await page.route('**/conversations/c1', async (route) => {
    if (route.request().method() !== 'DELETE') return route.fallback()
    await released
    rows = rows.slice(1)
    await route.fulfill({ status: 204, headers: { 'access-control-allow-origin': '*' } })
  })
  await signIn(page)
  await page.getByRole('link', { name: `Preguntar sobre ${LONG}` }).click()
  const toggle = page.getByRole('button', { name: 'Mostrar u ocultar conversaciones' })
  await toggle.click()
  await page.getByRole('button', { name: `Eliminar la conversación «${PREVIEW}»` }).click()
  await page.getByRole('button', { name: 'Eliminar conversación', exact: true }).click()
  await toggle.click()
  await expect(toggle).toHaveAttribute('aria-expanded', 'false')

  answer()

  await expect(page.getByRole('heading', { name: 'Conversaciones' })).toBeFocused()
})

const AXE = join(process.cwd(), 'node_modules', 'axe-core', 'axe.min.js')

/** Serious and critical violations, colour contrast included (a real browser renders it). */
async function expectNoViolations(page: Page) {
  await page.addScriptTag({ path: AXE })
  const found = await page.evaluate(async () => {
    const axe = (window as unknown as { axe: typeof import('axe-core') }).axe
    const result = await axe.run(document)
    return result.violations
      .filter((item) => item.impact === 'serious' || item.impact === 'critical')
      .map((item) => `${item.id}: ${item.nodes.map((node) => node.target.join(' ')).join(', ')}`)
  })
  expect(found).toEqual([])
}

const CANVAS = { light: 'rgb(244, 247, 247)', dark: 'rgb(15, 23, 24)' } as const
const background = (page: Page) =>
  page.evaluate(() => getComputedStyle(document.body).backgroundColor)

for (const scheme of ['light', 'dark'] as const) {
  for (const screen of SCREENS) {
    test(`${screen.name} fits every width and passes the scan in ${scheme}`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme })
      await screen.open(page)
      expect(await background(page)).toBe(CANVAS[scheme])
      await expectNoViolations(page)
      await expectLayout(page)
    })
  }

  test(`the three theme options work on a ${scheme} system`, async ({ page }) => {
    const other = scheme === 'light' ? 'dark' : 'light'
    await page.emulateMedia({ colorScheme: scheme })
    await mockApi(page, {})
    await page.goto('/login')
    const theme = page.getByRole('combobox', { name: 'Tema' })
    await expect(theme).toHaveValue('system')
    expect(await background(page)).toBe(CANVAS[scheme])

    await theme.selectOption(other)
    expect(await background(page)).toBe(CANVAS[other])
    await page.reload()
    await expect(theme).toHaveValue(other)
    expect(await background(page)).toBe(CANVAS[other])

    await theme.selectOption(scheme)
    expect(await background(page)).toBe(CANVAS[scheme])

    await theme.selectOption('system')
    await page.emulateMedia({ colorScheme: other })
    expect(await background(page)).toBe(CANVAS[other])
  })
}

test('the narrow menu works with the keyboard and shows a long subject name', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 800 })
  await openChat(page)
  const menu = page.getByRole('button', { name: 'Menú' })
  const subjects = page.getByRole('link', { name: 'Asignaturas', exact: true })
  await expect(subjects).toBeHidden()

  await menu.focus()
  await page.keyboard.press('Enter')
  await expect(menu).toHaveAttribute('aria-expanded', 'true')
  await expect(page.getByRole('navigation', { name: LONG })).toBeVisible()
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  )
  expect(overflow).toBeLessThanOrEqual(0)
  await page.keyboard.press('Escape')
  await expect(subjects).toBeHidden()
  await expect(menu).toBeFocused()

  await openMenu(page)
  await subjects.focus()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('heading', { level: 1, name: 'Mis asignaturas' })).toBeVisible()
  await expect(subjects).toBeHidden()
})

test('the collapsed side bar keeps the name of every destination', async ({ page }) => {
  await openChat(page)
  const names = () =>
    page
      .getByRole('navigation')
      .getByRole('link')
      .evaluateAll((links) => links.map((link) => link.textContent))
  const before = await names()

  const collapse = page.getByRole('button', { name: 'Contraer navegación' })
  await collapse.focus()
  await page.keyboard.press('Enter')

  await expect(page.getByRole('button', { name: 'Expandir navegación' })).toBeFocused()
  expect(await names()).toEqual(before)
  await expectLayout(page)
})

test('ninety days of columns scroll inside their panel, without squeezing or page scroll', async ({
  page,
}) => {
  const data = usage()
  const days = Array.from({ length: 90 }, (_, at) => ({
    ...data.days[1]!,
    day: new Date(Date.UTC(2026, 8, 12 + at)).toISOString().slice(0, 10),
  }))
  await mockApi(page, {
    ...signInHandlers(admin),
    'GET /admin/llm-usage': () => ({ status: 200, body: { ...data, days } }),
  })
  await signInAs(page, admin)
  await goInApp(page, '/admin/usage')
  const plot = page.getByRole('group', { name: 'Llamadas y fallos por día' })
  await expect(plot).toBeVisible()
  await expectLayout(page)

  // It starts at the latest day, the labels do not overlap and the keyboard reaches it.
  const state = await plot.evaluate((element) => ({
    atEnd: element.scrollLeft + element.clientWidth >= element.scrollWidth - 1,
    overlaps: Array.from(element.querySelectorAll('[data-plot] > div')).filter(
      (column) => column.lastElementChild!.scrollWidth > column.clientWidth + 1,
    ).length,
  }))
  expect(state).toEqual({ atEnd: true, overlaps: 0 })
  await plot.focus()
  await expect(plot).toBeFocused()
  await expectNoViolations(page)
})
