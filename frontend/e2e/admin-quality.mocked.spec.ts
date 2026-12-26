import { expect, test, type Page } from '@playwright/test'
import { join } from 'node:path'
import {
  assessment,
  DEEPEVAL_ID,
  deepevalRun,
  LATER_ID,
  qualityRun,
  runDetail,
  runList,
} from '../src/tests/quality.ts'
import { mockApi, signInHandlers, student, teacher, type Handlers } from './support/mockApi.ts'

const admin = { ...teacher, name: 'Alex Admin', email: 'admin@example.com', role: 'admin' as const }

async function signIn(page: Page, email: string) {
  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill(email)
  await page.getByLabel('Contraseña').fill('a-very-long-password')
  await page.getByRole('button', { name: 'Entrar' }).click()
}

const noOverflow = (page: Page) =>
  page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)

test('an administrator reads the quality results in both themes and at phone width', async ({
  page,
}) => {
  const reads: string[] = []
  const handlers: Handlers = {
    ...signInHandlers(admin),
    'GET /admin/rag-quality/runs': (request) => {
      reads.push(request.method())
      return { status: 200, body: runList() }
    },
    [`GET /admin/rag-quality/runs/${DEEPEVAL_ID}`]: () => ({ status: 200, body: runDetail() }),
  }
  await mockApi(page, handlers)
  await signIn(page, admin.email)

  await page.getByRole('navigation').getByRole('link', { name: 'Calidad de IA' }).click()

  await expect(page).toHaveURL(/\/admin\/quality$/)
  await expect(page.getByRole('region', { name: 'RAGAS' })).toContainText('Fidelidad')
  await expect(page.getByRole('region', { name: 'DeepEval' })).toContainText('GO limitado')
  await expect(page.getByRole('table', { name: 'Consumo de evaluación' })).toContainText(
    'No disponible',
  )
  for (const theme of ['dark', 'light']) {
    await page.getByRole('banner').getByRole('combobox').selectOption(theme)
    expect(await noOverflow(page)).toBe(true)
  }

  await page.getByRole('tab', { name: 'Resumen' }).press('ArrowRight')
  await expect(page).toHaveURL(/\?tab=runs$/)
  await expect(page.getByRole('table', { name: 'Ejecuciones de evaluación' })).toBeVisible()

  await page.getByRole('tab', { name: 'Comparativas' }).click()
  await expect(page.getByText('Aún no hay ejecuciones compatibles')).toBeVisible()

  await page.setViewportSize({ width: 360, height: 800 })
  for (const tab of ['Resumen', 'Ejecuciones', 'Comparativas', 'Detalle por caso']) {
    await page.getByRole('tab', { name: tab }).click()
    await expect(page.getByRole('tabpanel')).toBeVisible()
    expect(await noOverflow(page)).toBe(true)
  }
  await expect(page.getByRole('table', { name: 'Casos de la ejecución' })).toBeVisible()
  expect(new Set(reads)).toEqual(new Set(['GET']))
})

const AXE = join(process.cwd(), 'node_modules', 'axe-core', 'axe.min.js')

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

/** Synthetic later runs: one that lost an answer and one that only lacks cases. */
const laterRuns = [
  deepevalRun({
    run_id: LATER_ID,
    date: '2027-01-05',
    is_baseline: false,
    answered_count: 27,
    assessment: assessment({
      status: 'regression',
      coverage_complete: true,
      lost_answers: ['ans-lost'],
    }),
  }),
  qualityRun({
    run_id: 'd'.repeat(16),
    date: '2027-01-06',
    is_baseline: false,
    case_count: 20,
    answered_count: 18,
    assessment: assessment({
      status: 'incomplete',
      coverage_complete: false,
      missing_cases: ['ans-gone'],
      absent_reasons: [],
    }),
  }),
]

test('the reference state, a regression and an incomplete run read in words', async ({ page }) => {
  let list = runList()
  await mockApi(page, {
    ...signInHandlers(admin),
    'GET /admin/rag-quality/runs': () => ({ status: 200, body: list }),
  })
  await signIn(page, admin.email)
  await page.getByRole('navigation').getByRole('link', { name: 'Calidad de IA' }).click()

  const ragas = page.getByRole('region', { name: 'RAGAS' })
  await expect(ragas).toContainText('Referencia')
  await expect(ragas).toContainText('Umbrales sin calibrar')
  await expect(page.getByText('Sin regresión detectada')).toHaveCount(0)

  list = runList([...laterRuns, deepevalRun(), qualityRun()])
  await page.getByRole('tab', { name: 'Ejecuciones' }).click()
  await page.reload()
  await signIn(page, admin.email)
  await page.getByRole('navigation').getByRole('link', { name: 'Calidad de IA' }).click()
  await expect(page.getByRole('region', { name: 'DeepEval' })).toContainText('Regresión')
  await expect(ragas).toContainText('Ejecución incompleta')
  await page.getByRole('tab', { name: 'Ejecuciones' }).click()

  const reasons = page.getByRole('region', { name: 'Evaluación frente a la referencia' })
  await expect(reasons).toContainText('Respuestas perdidas: ans-lost (se abstuvo)')
  await expect(reasons).toContainText('Casos ausentes: ans-gone')
  await expect(
    page.getByRole('table', { name: 'Histórico: Corrección experimental' }),
  ).toContainText('Regresión')
  // The history tables show every column without scrolling on a desktop window.
  for (const table of await page.getByRole('group', { name: /^Histórico/ }).all()) {
    expect(await table.evaluate((box) => box.scrollWidth <= box.clientWidth)).toBe(true)
  }

  for (const theme of ['dark', 'light']) {
    await page.getByRole('banner').getByRole('combobox').selectOption(theme)
    for (const width of [1280, 360]) {
      await page.setViewportSize({ width, height: 900 })
      expect(await noOverflow(page)).toBe(true)
      await expectNoViolations(page)
    }
    await page.setViewportSize({ width: 1280, height: 900 })
  }
  await page.screenshot({ path: 'test-results/quality-assessment.png', fullPage: true })
})

for (const [role, user] of [
  ['student', student],
  ['teacher', teacher],
] as const) {
  test(`a ${role} is offered no quality link and cannot open the screen`, async ({ page }) => {
    const calls: string[] = []
    page.on('request', (request) => calls.push(request.url()))
    await mockApi(page, {
      ...signInHandlers(user),
      'GET /subjects': () => ({ status: 200, body: [] }),
    })
    await signIn(page, user.email)
    await expect(page).toHaveURL(/\/subjects$/)
    await expect(page.getByRole('link', { name: 'Calidad de IA' })).toHaveCount(0)

    // A full load would drop the session kept in memory, so the address is changed in place.
    await page.evaluate(() => {
      window.history.pushState({}, '', '/admin/quality')
      window.dispatchEvent(new PopStateEvent('popstate'))
    })

    await expect(page.getByRole('heading', { name: 'Acceso no permitido' })).toBeVisible()
    expect(calls.filter((url) => url.includes('/rag-quality'))).toEqual([])
  })
}
