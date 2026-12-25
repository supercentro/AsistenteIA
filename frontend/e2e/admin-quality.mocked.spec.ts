import { expect, test, type Page } from '@playwright/test'
import { DEEPEVAL_ID, runDetail, runList } from '../src/tests/quality.ts'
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
