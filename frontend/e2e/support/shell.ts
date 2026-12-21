import { expect, type Page } from '@playwright/test'

/** Signed in: the frame shows the menu button (narrow) or the sign-out button (wide). */
export async function expectSignedIn(page: Page) {
  await expect(page.getByRole('button', { name: /^(Menú|Cerrar sesión)$/ })).toBeVisible()
}

/** Below 768 px the navigation is behind the menu button. */
export async function openMenu(page: Page) {
  await page.getByRole('button', { name: 'Menú' }).click()
}
