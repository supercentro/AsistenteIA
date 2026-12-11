import { expect, test, type Page } from '@playwright/test'
import { emptyUsage, usage } from '../src/tests/usage.ts'
import { mockApi, signInHandlers, student, teacher, type Handlers } from './support/mockApi.ts'

const admin = { ...teacher, name: 'Alex Admin', email: 'admin@example.com', role: 'admin' as const }

async function signIn(page: Page, email: string) {
  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill(email)
  await page.getByLabel('Contraseña').fill('a-very-long-password')
  await page.getByRole('button', { name: 'Entrar' }).click()
}

test('an administrator reaches the usage screen from the navigation and filters it', async ({
  page,
}) => {
  const queries: string[] = []
  const handlers: Handlers = {
    ...signInHandlers(admin),
    'GET /admin/llm-usage': (request) => {
      const query = new URL(request.url()).searchParams
      queries.push(query.toString())
      return { status: 200, body: query.get('model') === 'm2' ? emptyUsage() : usage() }
    },
  }
  await mockApi(page, handlers)
  await signIn(page, admin.email)

  await page.getByRole('navigation').getByRole('link', { name: 'Consumo del modelo' }).click()

  await expect(page).toHaveURL(/\/admin\/usage$/)
  await expect(page.getByRole('table', { name: 'Llamadas y fallos por día' })).toBeVisible()
  await expect(page.getByRole('table', { name: 'Coste estimado por día' })).toContainText(
    'Desconocido',
  )
  await expect(page.getByText('Límite superado')).toBeVisible()
  await expect(page.getByText('No se puede comprobar')).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(
    true,
  )

  await page.setViewportSize({ width: 360, height: 800 })
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(
    true,
  )

  // The model offered by the data; the empty answer says so and keeps the budget.
  await page.getByLabel('Modelo').selectOption('m2')
  await page.getByRole('button', { name: 'Aplicar filtros' }).click()
  await expect(page.getByText('No hay registros de consumo en el periodo elegido.')).toBeVisible()
  expect(queries).toEqual(['', 'model=m2'])
})

for (const [role, user] of [
  ['student', student],
  ['teacher', teacher],
] as const) {
  test(`a ${role} is offered no usage link and cannot open the screen`, async ({ page }) => {
    const handlers: Handlers = {
      ...signInHandlers(user),
      'GET /subjects': () => ({ status: 200, body: [] }),
    }
    const mock = await mockApi(page, handlers)
    await signIn(page, user.email)
    await expect(page).toHaveURL(/\/subjects$/)
    await expect(page.getByRole('link', { name: 'Consumo del modelo' })).toHaveCount(0)

    // A full load would drop the session kept in memory, so the address is changed in place.
    await page.evaluate(() => {
      window.history.pushState({}, '', '/admin/usage')
      window.dispatchEvent(new PopStateEvent('popstate'))
    })

    await expect(page.getByRole('heading', { name: 'Acceso no permitido' })).toBeVisible()
    expect(JSON.stringify(mock)).not.toContain('llm-usage')
  })
}
