import { join } from 'node:path'
import { expect, test } from '@playwright/test'
import { SCREENS } from './support/screens.ts'

// Opens every screen. With SCREENSHOT_DIR set it also saves one full-page image of each, at the
// desktop and the narrow width and in both system themes (evidence of the change).
const DIR = process.env.SCREENSHOT_DIR
const VIEWS = DIR
  ? ([
      ['light', 1280],
      ['light', 360],
      ['dark', 1280],
    ] as const)
  : ([['light', 1280]] as const)

for (const screen of SCREENS) {
  test(`${screen.name} opens`, async ({ page }) => {
    for (const [scheme, width] of VIEWS) {
      await page.emulateMedia({ colorScheme: scheme })
      await page.setViewportSize({ width, height: 800 })
      await page.unrouteAll()
      await screen.open(page)
      // A mocked screen that shows a retry control was not given the data it asked for.
      await expect(page.getByRole('button', { name: 'Reintentar' })).toHaveCount(0)
      if (DIR) {
        await page.screenshot({
          path: join(DIR, `${screen.name}-${scheme}-${width}.jpg`),
          quality: 70,
          fullPage: true,
        })
      }
    }
  })
}
