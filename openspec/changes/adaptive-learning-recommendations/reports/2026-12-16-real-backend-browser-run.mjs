// Browser run of the practice suggestions against a REAL backend (task 7.1 of adaptive-learning-recommendations).
//
// Disposable stack only: API + worker under the restricted roles (fake model, fake embedder), a
// disposable PostgreSQL cluster, Vite on a free port. Fictitious data. Playwright as a library (not
// the MCP, which would write logs into the owner's folder), run from `frontend/`.
// The curl phase (reports/2026-12-16-curl-manual-testing.txt) created the teacher, the student, the
// subject, two documents, six published questions and ONE saved practice with three wrong answers.
// Environment: API, WEB, STUDENT_PASSWORD, SUBJECT, APUNTES, GUIA.
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { chromium } from '@playwright/test'

const { API, WEB, STUDENT_PASSWORD, SUBJECT, APUNTES, GUIA } = process.env
const STUDENT = 'student-alr@example.com'
const AXE = join(process.cwd(), 'node_modules', 'axe-core', 'axe.min.js')
const results = []

function check(name, ok, detail = '') {
  results.push({ name, ok })
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? `  (${detail})` : ''}`)
}

const browser = await chromium.launch()
const context = await browser.newContext({ viewport: { width: 320, height: 800 } })
const page = await context.newPage()
const requests = []
page.on('request', (r) => {
  if (r.url().startsWith(API)) requests.push(`${r.method()} ${new URL(r.url()).pathname}`)
})
const pageErrors = []
page.on('pageerror', (e) => pageErrors.push(String(e)))
const axeSource = readFileSync(AXE, 'utf8')

async function audit(label) {
  const horizontal = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)
  check(`${label}: no horizontal scroll at 320 px`, !horizontal)
  await page.evaluate(axeSource)
  const violations = await page.evaluate(async () => (await window.axe.run(document)).violations.map((v) => v.id))
  check(`${label}: axe reports no violation`, violations.length === 0, violations.join(','))
}

await page.goto(`${WEB}/login`)
await page.getByLabel('Correo electrónico').fill(STUDENT)
await page.getByLabel('Contraseña').fill(STUDENT_PASSWORD)
await page.getByRole('button', { name: 'Entrar' }).click()
const box = page.getByRole('checkbox')
await Promise.race([box.waitFor(), page.getByText('Bases de datos ficticias').first().waitFor()])
if (await box.isVisible()) {
  const content = await page.content()
  check('the consent step shows the new policy version 2026-12-v3', content.includes('2026-12-v3'))
  const text = await page.locator('main').innerText()
  check('the policy names the suggestions of what to practise next', /sugerencias de qué practicar/.test(text))
  await box.check()
  await page.getByRole('button', { name: 'Aceptar y continuar' }).click()
}
await page.getByText('Bases de datos ficticias').first().waitFor()

// The token lives in memory: every move below is a click inside the application, never a reload.
await page.getByRole('link', { name: 'Mi progreso' }).click()
await page.waitForURL(/\/practice-overview$/)
await page.locator(`a[href$="/subjects/${SUBJECT}/practice-history"]`).first().waitFor()
requests.length = 0
await page.locator(`a[href$="/subjects/${SUBJECT}/practice-history"]`).first().click()
await page.waitForURL(/\/practice-history$/)
const panel = page.getByRole('region', { name: 'Qué practicar ahora' })
await panel.waitFor()
await page.getByText('Cargando las sugerencias').waitFor({ state: 'detached' })
const text = await panel.innerText()
check(
  'a reinforce suggestion for the practised file (3 of 3 wrong, topic Claves)',
  /Reforzar «Claves» de apuntes-alr\.txt: 3 de 3 preguntas distintas están mal/.test(text),
  text.replace(/\s+/g, ' ').slice(0, 200),
)
check(
  'a start suggestion for the untouched file (3 published)',
  /Empezar guia-alr\.txt: tiene 3 preguntas publicadas y no guardó respuestas\./.test(text),
)
check('the rule behind each suggestion is shown', /Regla: al menos 3 preguntas distintas/.test(text) && /Regla: documento con preguntas y sin respuestas/.test(text))
check('the panel says it is made by fixed rules with no model', /sin ningún modelo de inteligencia artificial/.test(text))
check('no grade or score words in the panel', !/\bnota de\b|calificaci[óo]n:|puntaje|ranking/i.test(text))
await audit('history with suggestions')
const get = requests.filter((r) => r.includes('practice-recommendations'))
check('the panel issued exactly one recommendations request', get.length === 1, get.join(';'))
const nonGet = requests.filter((r) => !r.startsWith('GET '))
check('the visit issued only GET requests', nonGet.length === 0, nonGet.join(';'))
const stored = await page.evaluate(() => JSON.stringify([{ ...localStorage }, { ...sessionStorage }]))
check('nothing of the suggestions is kept in the browser storage', !/apuntes-alr|Claves|reinforce/.test(stored))

// The link goes to the practice page of that file, without pages.
const link = panel.getByRole('link', { name: 'Practicar guia-alr.txt' })
check('the start suggestion links to the practice page of the file', (await link.getAttribute('href')) === `/subjects/${SUBJECT}/practice/${GUIA}`)
await link.click()
await page.waitForURL(new RegExp(`/practice/${GUIA}$`))
check('the link opens the practice page of that file', true)
check('no uncaught page error', pageErrors.length === 0, pageErrors.join(';'))

await browser.close()
const failed = results.filter((r) => !r.ok)
console.log(`SUMMARY ${results.length - failed.length} passed, ${failed.length} failed`)
if (failed.length) process.exit(1)
