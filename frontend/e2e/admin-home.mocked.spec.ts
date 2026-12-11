import { expect, test } from '@playwright/test'
import { mockApi, signInHandlers, teacher, type Handlers } from './support/mockApi.ts'

const admin = { ...teacher, name: 'Alex Admin', email: 'admin@example.com', role: 'admin' as const }

test('an administrator signs in to an empty home and asks for no course data', async ({ page }) => {
  const handlers: Handlers = signInHandlers(admin)
  await mockApi(page, handlers)
  const apiPaths: string[] = []
  page.on('request', (request) => {
    const url = new URL(request.url())
    if (url.pathname.startsWith('/api/')) apiPaths.push(url.pathname)
  })

  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill(admin.email)
  await page.getByLabel('Contraseña').fill('a-very-long-password')
  await page.getByRole('button', { name: 'Entrar' }).click()

  await expect(page).toHaveURL(/\/admin$/)
  await expect(page.getByRole('heading', { level: 1, name: 'Administración' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Asignaturas' })).toHaveCount(0)
  expect(apiPaths.filter((path) => !/\/(auth\/login|users\/me)$/.test(path))).toEqual([])
})
