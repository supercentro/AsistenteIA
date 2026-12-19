import { expect, test } from '@playwright/test'
import { hasCredentials, signIn } from './support/syntheticWorld.ts'

/**
 * A student practises with the published questions of the disposable verification stack (the harness
 * generates and publishes them with the substitute model). The answers are checked in the browser; only an
 * explicit save sends them. Skipped unless E2E_REAL_BACKEND=1 and the student credentials are given.
 */
test.describe('student practice on the real backend', () => {
  test.skip(!hasCredentials('STUDENT'), 'needs E2E_REAL_BACKEND=1 and the student credentials')

  test('practises without sending anything, then reads the summary', async ({ page }) => {
    const posts: string[] = []
    page.on('request', (r) => {
      if (r.method() === 'POST' && r.url().includes('/practice/')) posts.push(r.url())
    })
    await signIn(page, 'STUDENT')
    await page.getByRole('link', { name: 'Practicar con preguntas de EAV Bases de Datos' }).click()
    await page
      .getByRole('link', { name: /^Practicar con .+\.pdf$/ })
      .first()
      .click()
    await expect(page.getByRole('heading', { name: /^Pregunta 1 de / })).toBeVisible()
    for (;;) {
      await page.getByRole('radio').first().check()
      const check = page.getByRole('button', { name: 'Comprobar' })
      await check.click()
      const next = page.getByRole('button', { name: 'Siguiente pregunta' })
      if (await next.isVisible().catch(() => false)) await next.click()
      else break
    }
    await expect(page.getByRole('heading', { name: 'Resumen de esta práctica' })).toBeVisible()
    expect(posts).toEqual([])
  })
})
