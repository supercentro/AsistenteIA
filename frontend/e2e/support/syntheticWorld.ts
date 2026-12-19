import { createHmac } from 'node:crypto'
import { expect, type Page } from '@playwright/test'

/**
 * Shared by the `*.real-backend.spec.ts` files of the change `experimental-activation-verification`.
 * They run only against the DISPOSABLE verification stack (synthetic accounts, substitute models), never
 * against the owner's stack, and only with E2E_REAL_BACKEND=1 and the credentials in the environment:
 *
 *   E2E_<ROLE>_EMAIL / E2E_<ROLE>_PASSWORD for TEACHER, STUDENT; E2E_ADMIN_EMAIL, E2E_ADMIN_PASSWORD and
 *   E2E_ADMIN_TOTP_SECRET (base32) for the administrator.
 */
// The base URL must be given explicitly and must not be the owner's stack (5173) or its API (8000).
const base = process.env.E2E_BASE_URL ?? ''
const api = process.env.E2E_API_URL ?? ''
export const enabled =
  process.env.E2E_REAL_BACKEND === '1' &&
  base !== '' &&
  !/:5173(\/|$)/.test(base) &&
  !/:8000(\/|$)/.test(api)

export function credentials(role: 'TEACHER' | 'STUDENT' | 'ADMIN'): {
  email: string
  password: string
} {
  return {
    email: process.env[`E2E_${role}_EMAIL`] ?? '',
    password: process.env[`E2E_${role}_PASSWORD`] ?? '',
  }
}

export function hasCredentials(...roles: Array<'TEACHER' | 'STUDENT' | 'ADMIN'>): boolean {
  return (
    enabled && roles.every((r) => credentials(r).email !== '' && credentials(r).password !== '')
  )
}

export function totp(secretBase32: string, at = Date.now()): string {
  const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'
  let bits = ''
  for (const c of secretBase32.replace(/=+$/, '').toUpperCase()) {
    bits += alphabet.indexOf(c).toString(2).padStart(5, '0')
  }
  const bytes = Buffer.from(bits.match(/.{8}/g)!.map((b) => parseInt(b, 2)))
  const counter = Buffer.alloc(8)
  counter.writeBigUInt64BE(BigInt(Math.floor(at / 1000 / 30)))
  const mac = createHmac('sha1', bytes).update(counter).digest()
  const offset = mac[mac.length - 1] & 0x0f
  const code = (mac.readUInt32BE(offset) & 0x7fffffff) % 1_000_000
  return String(code).padStart(6, '0')
}

export async function signIn(page: Page, role: 'TEACHER' | 'STUDENT'): Promise<void> {
  const { email, password } = credentials(role)
  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill(email)
  await page.getByLabel('Contraseña').fill(password)
  await page.getByRole('button', { name: 'Entrar' }).click()
  await expect(page.getByRole('button', { name: 'Cerrar sesión' })).toBeVisible()
}

export async function signInAdmin(page: Page): Promise<void> {
  const { email, password } = credentials('ADMIN')
  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill(email)
  await page.getByLabel('Contraseña').fill(password)
  await page.getByRole('button', { name: 'Entrar' }).click()
  await expect(page.getByRole('heading', { name: 'Verificación en dos pasos' })).toBeVisible()
  await page
    .getByLabel('Código de verificación')
    .fill(totp(process.env.E2E_ADMIN_TOTP_SECRET ?? ''))
  await page.getByRole('button', { name: 'Verificar' }).click()
  await expect(page).toHaveURL(/\/admin$/)
}
