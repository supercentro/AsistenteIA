import { expect, test } from '@playwright/test'
import { hasCredentials, signIn } from './support/syntheticWorld.ts'

/**
 * The teacher pages are closed to a student on the disposable verification stack: the entry link is absent and
 * opening the route inside the application never receives a 200 from the aggregate endpoints. (The session lives
 * in memory, so a reload would end it; the move is a history navigation inside the application.)
 */
test.describe('teacher pages are closed to a student on the real backend', () => {
  test.skip(!hasCredentials('STUDENT'), 'needs E2E_REAL_BACKEND=1 and the student credentials')

  test('a student never gets the aggregate pages', async ({ page }) => {
    const served: string[] = []
    page.on('response', (r) => {
      if (/\/activity(\/|\?|$)/.test(r.url()) && r.status() === 200) served.push(r.url())
    })
    await signIn(page, 'STUDENT')
    await expect(page.getByRole('link', { name: 'Ver actividad' })).toHaveCount(0)
    await page.evaluate(() => {
      window.history.pushState({}, '', '/subjects/00000000-0000-0000-0000-000000000000/activity')
      window.dispatchEvent(new PopStateEvent('popstate'))
    })
    await expect(
      page.getByRole('heading', { level: 1, name: 'Actividad de la asignatura' }),
    ).toHaveCount(0)
    expect(served).toEqual([])
  })
})
