import { expect, test, type Page } from '@playwright/test'
import { hasCredentials, signIn } from './support/syntheticWorld.ts'

/** Explanation preferences of a student on the disposable verification stack (switch preferences on). */
test.describe('student preferences on the real backend', () => {
  test.skip(!hasCredentials('STUDENT'), 'needs E2E_REAL_BACKEND=1 and the student credentials')

  async function openPanel(page: Page) {
    await page.getByRole('link', { name: 'Preguntar sobre EAV Bases de Datos' }).click()
    const panel = page.getByRole('region', { name: 'Cómo prefiere que le expliquen' })
    await expect(panel).toBeVisible()
    // The panel arrives collapsed: open it with the keyboard.
    await panel.locator('summary').focus()
    await page.keyboard.press('Enter')
    return panel
  }

  test('chooses closed options, saves them, and removes them', async ({ page }) => {
    await signIn(page, 'STUDENT')
    let panel = await openPanel(page)
    const length = panel.getByRole('group', { name: 'Largo de la respuesta' })
    await length.getByRole('radio', { name: 'Breve' }).check()
    await panel.getByRole('button', { name: 'Guardar preferencias' }).click()

    // The session lives in memory: leave and come back inside the application, not with a reload.
    await page.getByRole('link', { name: 'Volver a las asignaturas' }).click()
    panel = await openPanel(page)
    await expect(
      panel
        .getByRole('group', { name: 'Largo de la respuesta' })
        .getByRole('radio', { name: 'Breve' }),
    ).toBeChecked()

    await panel.getByRole('button', { name: 'Quitar mis preferencias de esta asignatura' }).click()
    await expect(
      panel
        .getByRole('group', { name: 'Largo de la respuesta' })
        .getByRole('radio', { name: 'Sin preferencia' }),
    ).toBeChecked()
  })
})
