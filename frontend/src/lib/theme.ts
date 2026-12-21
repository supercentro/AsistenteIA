/**
 * The theme choice. It is the only value the application keeps in the browser, and only when the
 * user picks light or dark: selecting the system removes it. CSS follows the system by itself
 * while the root carries no `data-theme` attribute.
 */
export const THEME_STORAGE_KEY = 'asistenteia.theme'

export type ThemeChoice = 'system' | 'light' | 'dark'

export function isThemeChoice(value: unknown): value is ThemeChoice {
  return value === 'system' || value === 'light' || value === 'dark'
}

function apply(choice: ThemeChoice): void {
  if (choice === 'system') {
    delete document.documentElement.dataset.theme
  } else {
    document.documentElement.dataset.theme = choice
  }
}

export function currentTheme(): ThemeChoice {
  const forced = document.documentElement.dataset.theme
  return isThemeChoice(forced) ? forced : 'system'
}

/** Applies what was remembered; anything else, or a storage that cannot be read, is the system. */
export function initTheme(): void {
  let stored: unknown = null
  try {
    stored = localStorage.getItem(THEME_STORAGE_KEY)
  } catch {
    // Storage blocked: follow the system.
  }
  apply(isThemeChoice(stored) ? stored : 'system')
}

export function setTheme(choice: ThemeChoice): void {
  apply(choice)
  try {
    if (choice === 'system') {
      localStorage.removeItem(THEME_STORAGE_KEY)
    } else {
      localStorage.setItem(THEME_STORAGE_KEY, choice)
    }
  } catch {
    // Storage blocked: the choice lasts until the page is loaded again.
  }
}
