import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

const SRC = join(process.cwd(), 'src')
const read = (file: string) => readFileSync(join(SRC, file), 'utf8')

function token(name: string): string {
  const match = new RegExp(`--color-${name}:\\s*(#[0-9a-f]{6});`, 'i').exec(read('index.css'))
  if (!match?.[1]) throw new Error(`missing token --color-${name}`)
  return match[1]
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
  ['on-accent', 'danger', 4.5],
  ['on-accent', 'danger-hover', 4.5],
  ['danger', 'surface', 4.5],
  ['danger-ink', 'danger-soft', 4.5],
  ['success-ink', 'success-soft', 4.5],
  ['info-ink', 'info-soft', 4.5],
  // Boundaries of controls and the focus ring.
  ['control-line', 'surface', 3],
  ['control-line', 'canvas', 3],
]

describe('design tokens', () => {
  it('uses the accent approved by the owner', () => {
    expect(token('accent')).toBe('#4338ca')
  })

  it.each(PAIRS)('%s on %s reaches %s:1', (foreground, background, minimum) => {
    expect(contrast(token(foreground), token(background))).toBeGreaterThanOrEqual(minimum)
  })
})

/** The redesigned screens and base components (KAN-4 extends this list). */
const REDESIGNED: readonly string[] = [
  'components/Alert.tsx',
  'components/AuthLayout.tsx',
  'components/Button.tsx',
  'components/Card.tsx',
  'components/ConfirmPanel.tsx',
  'components/EmptyState.tsx',
  'components/ErrorState.tsx',
  'components/FormField.tsx',
  'components/LoadingState.tsx',
  'components/PageHeader.tsx',
  'components/TextAreaField.tsx',
  'lib/styles.ts',
  'components/AppShell.tsx',
  'components/ChatThread.tsx',
  'components/ChatUnavailable.tsx',
  'components/ConversationList.tsx',
  'components/CreateSubjectForm.tsx',
  'components/HistorySection.tsx',
  'components/MessageBubble.tsx',
  'components/PolicyView.tsx',
  'components/PreferencesPanel.tsx',
  'components/QuestionBox.tsx',
  'components/SourcesBlock.tsx',
  'pages/ChatPage.tsx',
  'pages/ConsentPage.tsx',
  'pages/LoginPage.tsx',
  'pages/PrivacyPage.tsx',
  'pages/RegisterPage.tsx',
  'pages/SubjectsPage.tsx',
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
