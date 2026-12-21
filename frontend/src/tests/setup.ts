import '@testing-library/jest-dom/vitest'
import { cleanup, configure } from '@testing-library/react'
import { afterAll, afterEach, beforeAll, beforeEach, expect, vi } from 'vitest'
import { endSession, takeNotice } from '../lib/session'
import { THEME_STORAGE_KEY } from '../lib/theme'
import { server } from './server'

let storageWrites: ReturnType<typeof vi.spyOn>[] = []

// Waiting is cheap and a loaded machine (coverage, many files in parallel) is slow: a longer limit
// removes timing flakes without changing what a test proves.
configure({ asyncUtilTimeout: 3000 })

beforeAll(() => server.listen({ onUnhandledFrame: 'error' }))

beforeEach(() => {
  // The session must live in memory only: any storage or cookie write fails the test (L06 style guard).
  storageWrites = [vi.spyOn(Storage.prototype, 'setItem'), vi.spyOn(document, 'cookie', 'set')]
})

/** The one value the application may keep in the browser: an explicit theme choice. */
function isThemeChoice([key, value]: readonly unknown[]): boolean {
  return key === THEME_STORAGE_KEY && (value === 'light' || value === 'dark')
}

afterEach(() => {
  const writes = storageWrites.reduce(
    (total, spy) => total + spy.mock.calls.filter((call: unknown[]) => !isThemeChoice(call)).length,
    0,
  )
  storageWrites.forEach((spy) => spy.mockRestore())
  cleanup()
  endSession('signed-out')
  takeNotice()
  localStorage.clear()
  delete document.documentElement.dataset.theme
  server.resetHandlers()
  expect(writes, 'the application wrote to browser storage or cookies').toBe(0)
})

afterAll(() => server.close())
