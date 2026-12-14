import { createHmac } from 'node:crypto'
import { expect, test } from '@playwright/test'
import { mockApi, teacher, token, type Handlers } from './support/mockApi.ts'

/**
 * Change `admin-security`, PR-2: an administrator signs in with the password and then a one-time
 * code. The API is stubbed (as in the other mocked specs) but the code is computed here from a test
 * key with RFC 6238 (SHA-1, 30 s, six digits), and the stub accepts only the code of the current or previous step, and only one sign-in.
 */
const admin = { ...teacher, name: 'Alex Admin', email: 'admin@example.com', role: 'admin' as const }
const TEST_SECRET = Buffer.from('12345678901234567890') // RFC 6238 appendix B test key
const CHALLENGE = 'e2e-challenge-not-a-token'

function totp(secret: Buffer, step: number): string {
  const counter = Buffer.alloc(8)
  counter.writeBigUInt64BE(BigInt(step))
  const digest = createHmac('sha1', secret).update(counter).digest()
  const offset = digest[digest.length - 1] & 0x0f
  const value = digest.readUInt32BE(offset) & 0x7fffffff
  return String(value % 1_000_000).padStart(6, '0')
}

const currentStep = () => Math.floor(Date.now() / 1000 / 30)
const currentCode = () => totp(TEST_SECRET, currentStep())
// The 30 s step can change between typing the code and sending it: the previous one is valid too.
const isValidCode = (code: string) =>
  [currentStep(), currentStep() - 1].some((step) => code === totp(TEST_SECRET, step))

function handlers(log: string[]): Handlers {
  let accepted = false
  return {
    'POST /auth/login': () => ({
      status: 200,
      body: { mfa_required: true, challenge: CHALLENGE, expires_in: 300 },
    }),
    'POST /auth/mfa/verify': (request) => {
      const sent = request.postDataJSON() as { challenge: string; code: string }
      log.push(`verify ${sent.challenge === CHALLENGE ? 'challenge-ok' : 'challenge-wrong'}`)
      if (sent.challenge === CHALLENGE && isValidCode(sent.code) && !accepted) {
        accepted = true // a code is accepted once
        return { status: 200, body: token(900) }
      }
      return { status: 401, body: { code: 'INVALID_CREDENTIALS', message: 'x', details: null } }
    },
    'GET /users/me': () => ({ status: 200, body: admin }),
    'POST /auth/logout': () => {
      log.push('logout')
      return { status: 204 }
    },
  }
}

async function firstStep(page: import('@playwright/test').Page) {
  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill(admin.email)
  await page.getByLabel('Contraseña').fill('a-very-long-password')
  await page.getByRole('button', { name: 'Entrar' }).click()
  await expect(page.getByRole('heading', { name: 'Verificación en dos pasos' })).toBeVisible()
}

test('an administrator signs in with the password and then the code, and signs out', async ({
  page,
}) => {
  const log: string[] = []
  await mockApi(page, handlers(log))

  await firstStep(page)
  await expect(page).toHaveURL(/\/login$/) // the challenge is not a session
  await page.getByLabel('Código de verificación').fill(currentCode())
  await page.getByRole('button', { name: 'Verificar' }).click()

  await expect(page).toHaveURL(/\/admin$/)
  await expect(page.getByRole('heading', { level: 1, name: 'Administración' })).toBeVisible()
  expect(await page.evaluate(() => JSON.stringify({ ...localStorage, ...sessionStorage }))).toBe(
    '{}',
  )
  expect(await page.evaluate(() => document.cookie + location.href)).not.toContain(CHALLENGE)

  await page.getByRole('button', { name: 'Cerrar sesión' }).click()
  await expect(page).toHaveURL(/\/login$/)
  expect(log).toContain('logout')
})

test('a wrong code shows one generic error and stays on the code step', async ({ page }) => {
  const log: string[] = []
  await mockApi(page, handlers(log))
  await firstStep(page)

  await page.getByLabel('Código de verificación').fill('000000')
  await page.getByRole('button', { name: 'Verificar' }).click()

  await expect(page.getByRole('alert')).toHaveText('El código es incorrecto o venció.')
  await expect(page.getByLabel('Código de verificación')).toHaveValue('')
  await expect(page).toHaveURL(/\/login$/)
  await expect(page.getByText('Alex Admin')).toHaveCount(0)
})

test('going back discards the challenge and shows an empty password field', async ({ page }) => {
  await mockApi(page, handlers([]))
  await firstStep(page)

  await page.getByRole('button', { name: 'Volver' }).click()

  await expect(page.getByLabel('Contraseña')).toHaveValue('')
  await expect(page.getByLabel('Código de verificación')).toHaveCount(0)
})
