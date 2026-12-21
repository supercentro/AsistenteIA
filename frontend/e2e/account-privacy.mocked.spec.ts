import { join } from 'node:path'
import { expect, test, type Page } from '@playwright/test'
import { openMenu } from './support/shell.ts'
import {
  POLICY_VERSION,
  errorBody,
  mockApi,
  signInHandlers,
  student,
  subject,
  type Handlers,
} from './support/mockApi.ts'

const AXE = join(process.cwd(), 'node_modules', 'axe-core', 'axe.min.js')

// Spanish copy lives in src/lib/strings.es.ts; the texts used here are the visible labels.
async function signIn(page: Page) {
  await page.getByLabel('Correo electrónico').fill('ana@example.com')
  await page.getByLabel('Contraseña').fill('a-very-long-password')
  await page.getByRole('button', { name: 'Entrar' }).click()
}

const withdrawn = {
  ...student,
  consent_version: null,
  consent_withdrawn_at: '2026-11-30T12:00:00Z',
}

/** The stored profile changes when the withdrawal is answered, as the real API does. */
function withdrawalApi(deletions: string[]): Handlers {
  let stored = student
  return {
    ...signInHandlers(student, [subject({ name: 'Algebra Lineal' })]),
    'GET /users/me': () => ({ status: 200, body: stored }),
    'DELETE /users/me/consent': (request) => {
      deletions.push(request.url())
      stored = withdrawn
      return { status: 200, body: stored }
    },
  }
}

/** Serious and critical violations, colour contrast included (a real browser renders it). */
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

test('a student withdraws by keyboard at 320 px, is held and can accept again', async ({
  page,
}) => {
  const deletions: string[] = []
  await mockApi(page, {
    ...withdrawalApi(deletions),
    'POST /users/me/consent': () => ({
      status: 200,
      body: { ...student, consent_version: POLICY_VERSION },
    }),
  })
  await page.setViewportSize({ width: 320, height: 700 })
  await page.goto('/login')
  await signIn(page)
  await openMenu(page)
  await page.getByRole('link', { name: 'Mi cuenta' }).click()
  await expect(page.getByRole('heading', { level: 1, name: 'Mi cuenta' })).toBeFocused()

  const trigger = page.getByRole('button', { name: 'Retirar el consentimiento' })
  await trigger.focus()
  await page.keyboard.press('Enter')
  const group = page.getByRole('group', {
    name: '¿Retirar el consentimiento a la política de privacidad?',
  })
  await expect(group).toBeFocused()
  await expectNoSeriousViolations(page)
  await page.keyboard.press('Tab')
  await expect(page.getByRole('button', { name: 'Retirar consentimiento' })).toBeFocused()
  await page.keyboard.press('Enter')

  await expect(
    page.getByText('Se retiró el consentimiento. No se borró ningún dato.'),
  ).toBeVisible()
  expect(deletions).toHaveLength(1)
  await expectNoSeriousViolations(page)
  expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)).toBe(
    false,
  )

  // Held from now on: the subjects lead to the consent screen, with the wording of a withdrawal.
  await openMenu(page)
  await page.getByRole('link', { name: 'Asignaturas' }).click()
  await expect(page).toHaveURL(/\/consent$/)
  await expect(page.getByText('El consentimiento fue retirado.')).toBeVisible()
  await expect(page.getByText('cambió desde la última vez')).toHaveCount(0)

  await page.getByRole('checkbox').check()
  await page.getByRole('button', { name: 'Aceptar y continuar' }).click()
  await expect(page.getByRole('heading', { level: 1, name: 'Mis asignaturas' })).toBeVisible()
})

test('a student deletes the account by keyboard at 320 px after a wrong password', async ({
  page,
}) => {
  const sent: unknown[] = []
  await mockApi(page, {
    ...signInHandlers(student, [subject({ name: 'Algebra Lineal' })]),
    'DELETE /users/me': (request) => {
      const body = request.postDataJSON() as { password: string }
      sent.push(body)
      return body.password === 'the-right-password'
        ? { status: 204 }
        : { status: 403, body: errorBody('PASSWORD_CONFIRMATION_FAILED') }
    },
  })
  await page.setViewportSize({ width: 320, height: 700 })
  await page.goto('/login')
  await signIn(page)
  await openMenu(page)
  await page.getByRole('link', { name: 'Mi cuenta' }).click()

  await page.getByRole('button', { name: 'Eliminar la cuenta', exact: true }).focus()
  await page.keyboard.press('Enter')
  const group = page.getByRole('group', { name: '¿Eliminar la cuenta de forma definitiva?' })
  await expect(group).toBeFocused()
  await expect(
    group.getByRole('button', { name: 'Eliminar la cuenta definitivamente' }),
  ).toBeDisabled()
  await group.getByLabel('Contraseña actual').fill('a-wrong-password-1')
  await expectNoSeriousViolations(page)
  await group.getByRole('button', { name: 'Eliminar la cuenta definitivamente' }).click()

  await expect(
    page.getByText('La contraseña no es correcta. La cuenta no se eliminó.'),
  ).toBeVisible()
  await expect(page.getByLabel('Contraseña actual')).toHaveValue('')
  await expect(page).toHaveURL(/\/account$/)
  await expectNoSeriousViolations(page)

  await page.getByLabel('Contraseña actual').fill('the-right-password')
  await page.getByRole('button', { name: 'Eliminar la cuenta definitivamente' }).click()

  await expect(page).toHaveURL(/\/login$/)
  await expect(
    page.getByText('La cuenta se eliminó. Ya no se puede iniciar sesión con ella.'),
  ).toBeVisible()
  expect(sent).toEqual([{ password: 'a-wrong-password-1' }, { password: 'the-right-password' }])
  expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)).toBe(
    false,
  )
  expect(
    await page.evaluate(() => JSON.stringify({ ...localStorage, ...sessionStorage })),
  ).not.toContain('password')
})

test('cancelling the confirmation sends nothing', async ({ page }) => {
  const deletions: string[] = []
  await mockApi(page, withdrawalApi(deletions))
  await page.goto('/login')
  await signIn(page)
  await page.getByRole('link', { name: 'Mi cuenta' }).click()

  await page.getByRole('button', { name: 'Retirar el consentimiento' }).click()
  await page.getByRole('button', { name: 'Cancelar' }).click()

  await expect(page.getByRole('button', { name: 'Retirar el consentimiento' })).toBeFocused()
  expect(deletions).toEqual([])
})
