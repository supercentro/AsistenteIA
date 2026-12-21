import { afterEach, describe, expect, it, vi } from 'vitest'
import { THEME_STORAGE_KEY, currentTheme, initTheme, setTheme } from './theme'

const forced = () => document.documentElement.dataset.theme

afterEach(() => {
  vi.restoreAllMocks()
})

describe('theme choice', () => {
  it('follows the system by default and stores nothing', () => {
    initTheme()

    expect(currentTheme()).toBe('system')
    expect(forced()).toBeUndefined()
    expect(localStorage.length).toBe(0)
  })

  it.each(['light', 'dark'] as const)('forces and remembers %s', (choice) => {
    setTheme(choice)

    expect(forced()).toBe(choice)
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe(choice)
    expect(localStorage.length).toBe(1)
  })

  it('applies the remembered choice before anything is rendered', () => {
    localStorage.setItem(THEME_STORAGE_KEY, 'dark')

    initTheme()

    expect(forced()).toBe('dark')
    expect(currentTheme()).toBe('dark')
  })

  it('removes the value when the system is selected again', () => {
    setTheme('dark')

    setTheme('system')

    expect(forced()).toBeUndefined()
    expect(localStorage.length).toBe(0)
  })

  it('ignores a stored value that is not a theme', () => {
    vi.spyOn(Storage.prototype, 'getItem').mockReturnValue('<script>')

    initTheme()

    expect(forced()).toBeUndefined()
    expect(currentTheme()).toBe('system')
  })

  it('works when the storage cannot be used', () => {
    const refuse = () => {
      throw new DOMException('denied', 'SecurityError')
    }
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(refuse)
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(refuse)
    vi.spyOn(Storage.prototype, 'removeItem').mockImplementation(refuse)

    expect(() => initTheme()).not.toThrow()
    expect(() => setTheme('dark')).not.toThrow()
    expect(forced()).toBe('dark')
    expect(() => setTheme('system')).not.toThrow()
    expect(forced()).toBeUndefined()
  })
})
