import { readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

const SRC = join(process.cwd(), 'src')
const read = (file: string) => readFileSync(join(SRC, file), 'utf8')

const THEMES = ['light', 'dark'] as const
type Theme = (typeof THEMES)[number]

/** Each colour token is declared once, with the value of both themes. */
function token(name: string, theme: Theme): string {
  const match = new RegExp(
    `--color-${name}:\\s*light-dark\\(\\s*(#[0-9a-f]{6}),\\s*(#[0-9a-f]{6})\\s*\\);`,
    'i',
  ).exec(read('index.css'))
  const value = match?.[theme === 'light' ? 1 : 2]
  if (!value) throw new Error(`missing token --color-${name}`)
  return value
}

function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((at) => {
    const channel = parseInt(hex.slice(at, at + 2), 16) / 255
    return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4
  }) as [number, number, number]
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

function contrast(a: string, b: string): number {
  const [high, low] = [luminance(a), luminance(b)].sort((x, y) => y - x) as [number, number]
  return (high + 0.05) / (low + 0.05)
}

/** Foreground, background and the minimum ratio of WCAG 2.1 AA for that use. */
const PAIRS: ReadonlyArray<readonly [string, string, number]> = [
  ['ink', 'canvas', 4.5],
  ['ink', 'surface', 4.5],
  ['ink', 'accent-soft', 4.5],
  ['ink-muted', 'canvas', 4.5],
  ['ink-muted', 'surface', 4.5],
  ['ink-muted', 'accent-soft', 4.5],
  ['accent', 'canvas', 4.5],
  ['accent', 'surface', 4.5],
  ['accent', 'accent-soft', 4.5],
  ['on-accent', 'accent', 4.5],
  ['on-accent', 'accent-hover', 4.5],
  ['on-danger', 'danger', 4.5],
  ['on-danger', 'danger-hover', 4.5],
  ['danger', 'surface', 4.5],
  ['danger', 'canvas', 4.5],
  ['danger-ink', 'danger-soft', 4.5],
  ['success-ink', 'success-soft', 4.5],
  ['info-ink', 'info-soft', 4.5],
  ['success-ink', 'surface', 4.5],
  ['danger-ink', 'surface', 4.5],
  ['warning-ink', 'warning-soft', 4.5],
  // A border that marks a budget state (the text says it too).
  ['warning-line', 'surface', 3],
  ['danger', 'surface', 3],
  // Boundaries of controls and the focus ring.
  ['control-line', 'surface', 3],
  ['control-line', 'canvas', 3],
  // Table header bands and the navigation surface.
  ['ink', 'head', 4.5],
  ['ink-muted', 'head', 4.5],
  // The second series of a column chart.
  ['chart-alt', 'surface', 3],
  // Graphical marks that carry information: bars on their track.
  ['accent', 'line', 3],
]

describe('design tokens', () => {
  it('uses the turquoise accent approved by the owner', () => {
    expect([token('accent', 'light'), token('accent', 'dark')]).toEqual(['#0f766e', '#2dd4bf'])
  })

  it('follows the system unless the root forces one theme', () => {
    const css = read('index.css')
    expect(css).toMatch(/:root\s*\{[^}]*color-scheme:\s*light dark;/)
    expect(css).toMatch(/:root\[data-theme='light'\]\s*\{[^}]*color-scheme:\s*light;/)
    expect(css).toMatch(/:root\[data-theme='dark'\]\s*\{[^}]*color-scheme:\s*dark;/)
  })

  describe.each(THEMES)('%s theme', (theme) => {
    it.each(PAIRS)('%s on %s reaches %s:1', (foreground, background, minimum) => {
      expect(contrast(token(foreground, theme), token(background, theme))).toBeGreaterThanOrEqual(
        minimum,
      )
    })
  })
})

/** Every component and page, and the shared class lists. */
const REDESIGNED: readonly string[] = [
  ...['components', 'pages'].flatMap((directory) =>
    readdirSync(join(SRC, directory))
      .filter((name) => name.endsWith('.tsx') && !name.endsWith('.test.tsx'))
      .map((name) => `${directory}/${name}`),
  ),
  'lib/styles.ts',
]

const PALETTE =
  /\b(?:bg|text|border(?:-[tblrxy])?|ring|ring-offset|outline|fill|stroke|decoration|accent|divide)-(?:(?:slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-\d{2,3}|white|black)\b/g

describe('redesigned files take their colours from the tokens', () => {
  it('detects palette classes', () => {
    expect('border-t-slate-700 bg-white text-ink bg-accent-soft'.match(PALETTE)).toEqual([
      'border-t-slate-700',
      'bg-white',
    ])
  })

  it.each(REDESIGNED)('%s', (file) => {
    expect(read(file).match(PALETTE) ?? []).toEqual([])
  })
})

describe('focus stays visible in forced colours', () => {
  // `outline-none` removes the outline that forced-colours mode needs; box shadows are dropped there.
  it.each(REDESIGNED)('%s', (file) => {
    expect(read(file)).not.toContain('focus:outline-none')
  })
})
