import { expect, test } from '@playwright/test'
import { enabled, signInAdmin } from './support/syntheticWorld.ts'

/** The administrator signs in with the second step and reads the usage aggregates (disposable stack only). */
test.describe('administrator usage on the real backend', () => {
  test.skip(
    !enabled || !process.env.E2E_ADMIN_EMAIL || !process.env.E2E_ADMIN_TOTP_SECRET,
    'needs E2E_REAL_BACKEND=1 and the administrator credentials with the TOTP secret',
  )

  test('signs in with the code and reads the figures without any person or course', async ({
    page,
  }) => {
    await signInAdmin(page)
    await page.getByRole('navigation').getByRole('link', { name: 'Consumo del modelo' }).click()
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await expect(page.locator('body')).not.toContainText('@eav.example.com')
    await expect(page.locator('body')).not.toContainText('EAV Bases de Datos')
  })
})
