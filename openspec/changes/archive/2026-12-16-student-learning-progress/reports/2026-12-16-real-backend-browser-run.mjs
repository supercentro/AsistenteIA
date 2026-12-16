// Browser run of the three progress views against a REAL backend (task 7.1 of student-learning-progress).
//
// Disposable stack only: API + worker under the restricted roles (fake model, fake embedder), a
// disposable PostgreSQL cluster, Vite on a free port. Fictitious data. Playwright as a library (not
// the MCP, which would write logs into the owner's folder), run from `frontend/`:
//
//   node setup   -> teacher login, student registration, subject, upload, enrolment (writes state)
//   (the three published questions are inserted with SQL between the phases)
//   node run     -> student signs in, accepts the policy, saves three attempts, reads the views at 320 px
//
// Environment: API, WEB, TEACHER_PASSWORD, STATE (path of the state file).
import { readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { chromium } from '@playwright/test'

const API = process.env.API
const WEB = process.env.WEB
const STATE = process.env.STATE ?? '/tmp/real-state.json'
const TEACHER = 'teacher-slp@example.com'
const STUDENT = 'student-slp@example.com'
const STUDENT_PASSWORD = process.env.STUDENT_PASSWORD
const AXE = join(process.cwd(), 'node_modules', 'axe-core', 'axe.min.js')
const phase = process.argv[2]
const results = []

function check(name, ok, detail = '') {
  results.push({ name, ok })
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? `  (${detail})` : ''}`)
}

async function focused(page) {
  try {
    await page.waitForFunction(() => document.activeElement?.tagName === 'H1', null, { timeout: 5000 })
    return true
  } catch {
    return false
  }
}

async function call(method, path, token, body, form) {
  const headers = token ? { Authorization: `Bearer ${token}` } : {}
  if (body) headers['Content-Type'] = 'application/json'
  const res = await fetch(`${API}${path}`, {
    method,
    headers,
    body: form ?? (body ? JSON.stringify(body) : undefined),
  })
  const text = await res.text()
  return { status: res.status, json: text ? JSON.parse(text) : null }
}

async function login(email, password) {
  const res = await call('POST', '/auth/login', null, { email, password })
  if (res.status !== 200) throw new Error(`login ${email}: ${res.status}`)
  return res.json.access_token
}

async function setup() {
  const teacher = await login(TEACHER, process.env.TEACHER_PASSWORD)
  const reg = await call('POST', '/auth/register', null, {
    name: 'Estudiante SLP',
    email: STUDENT,
    password: STUDENT_PASSWORD,
  })
  if (reg.status !== 201) throw new Error(`register: ${reg.status}`)
  const subject = (await call('POST', '/subjects', teacher, { name: 'Bases de datos ficticias' })).json
  const form = new FormData()
  form.append('file', new Blob(['Las claves primarias identifican cada fila de una tabla. '.repeat(8)], { type: 'text/plain' }), 'apuntes-slp.txt')
  const up = await call('POST', `/subjects/${subject.id}/documents`, teacher, null, form)
  if (up.status !== 201 && up.status !== 202) throw new Error(`upload: ${up.status}`)
  let doc
  for (let i = 0; i < 60; i += 1) {
    const list = (await call('GET', `/subjects/${subject.id}/documents`, teacher)).json
    doc = list.find((d) => d.filename === 'apuntes-slp.txt')
    if (doc?.status === 'ready') break
    await new Promise((r) => setTimeout(r, 1000))
  }
  check('the worker processed the document (status ready)', doc?.status === 'ready', doc?.status)
  const enr = await call('POST', `/subjects/${subject.id}/enrollments`, teacher, { student_email: STUDENT })
  check('the student is enrolled', enr.status === 201, String(enr.status))
  writeFileSync(STATE, JSON.stringify({ subject: subject.id, document: doc.id, name: subject.name }))
  console.log(`STATE subject=${subject.id} document=${doc.id}`)
}

async function run() {
  const { subject, document, name } = JSON.parse(readFileSync(STATE, 'utf8'))
  const browser = await chromium.launch()
  const context = await browser.newContext({ viewport: { width: 320, height: 800 } })
  const page = await context.newPage()
  const requests = []
  page.on('request', (r) => {
    if (r.url().startsWith(API)) requests.push(`${r.method()} ${new URL(r.url()).pathname}`)
  })
  const pageErrors = []
  page.on('pageerror', (e) => pageErrors.push(String(e)))

  await page.goto(`${WEB}/login`)
  await page.getByLabel('Correo electrónico').fill(STUDENT)
  await page.getByLabel('Contraseña').fill(STUDENT_PASSWORD)
  await page.getByRole('button', { name: 'Entrar' }).click()
  await page.waitForURL(/\/(consent|subjects)$/)
  const box = page.getByRole('checkbox')
  // The application may pass through /subjects before it sends a student without consent to /consent.
  await Promise.race([box.waitFor(), page.getByText(name).first().waitFor()])
  if (await box.isVisible()) {
    check('the consent step shows the new policy version 2026-12-v2', (await page.content()).includes('2026-12-v2'))
    await box.check()
    await page.getByRole('button', { name: 'Aceptar y continuar' }).click()
  }
  await page.getByText(name).first().waitFor().catch(async (e) => {
    console.log(page.url(), (await page.locator('body').innerText()).replace(/\s+/g, ' ').slice(0, 300))
    throw e
  })

  // Three saved practices through the API, as the student (the practice UI is not under test here).
  const token = await page.evaluate(() => {
    for (const store of [localStorage, sessionStorage]) {
      for (const key of Object.keys(store)) {
        const v = store.getItem(key) ?? ''
        const m = v.match(/eyJ[\w-]+\.[\w-]+\.[\w-]+/)
        if (m) return m[0]
      }
    }
    return null
  })
  const tok = token ?? (await login(STUDENT, STUDENT_PASSWORD))
  const list = await call('GET', `/subjects/${subject}/practice/${document}`, tok)
  const questions = list.json.questions ?? list.json.items ?? list.json
  check('the student reads three published questions', Array.isArray(questions) && questions.length === 3, String(questions?.length))
  for (const picks of [[0, 0, 0], [2, 2, 0], [2, 2, 2]]) {
    const answers = questions.map((q, i) => ({ question_id: q.id, revision: q.revision ?? 1, selected_option: picks[i] }))
    const saved = await call('POST', `/subjects/${subject}/practice/${document}/attempts`, tok, {
      attempt_key: crypto.randomUUID(),
      answers,
    })
    if (![200, 201].includes(saved.status)) throw new Error(`save attempt: ${saved.status} ${JSON.stringify(saved.json)}`)
  }

  requests.length = 0
  const axeSource = readFileSync(AXE, 'utf8')
  async function audit(label) {
    const horizontal = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)
    check(`${label}: no horizontal scroll at 320 px`, !horizontal)
    await page.evaluate(axeSource)
    const violations = await page.evaluate(async () => (await window.axe.run(document)).violations.map((v) => v.id))
    check(`${label}: axe reports no violation`, violations.length === 0, violations.join(','))
  }

  // 1. Subjects page links to the overview.
  // The token lives in memory: every move below is a click inside the application, never a reload.
  await page.getByRole('link', { name: 'Mi progreso' }).click()
  await page.waitForURL(/\/practice-overview$/)
  await page.getByText(name).first().waitFor()
  await page.getByText(/Cargando/).waitFor({ state: 'detached' })
  check('overview: heading focused on arrival', await focused(page))
  const overviewText = await page.locator('main').innerText()
  check('overview: shows the subject with 3 attempts and 100 %', /3/.test(overviewText) && /100\s?%/.test(overviewText), overviewText.replace(/\s+/g, ' ').slice(0, 160))
  await audit('overview')

  // 2. Evolution of the document, from the history/progress panel link.
  await page.locator(`a[href$="/subjects/${subject}/practice-history"]`).first().click()
  await page.waitForURL(/\/practice-history$/)
  await page.getByRole('link', { name: /evolución/i }).first().waitFor()
  await page.getByText(/Cargando/).waitFor({ state: 'detached' })
  await audit('history with the evolution link')
  await page.getByRole('link', { name: /evolución/i }).first().click()
  await page.waitForURL(/\/practice-evolution\//)
  await page.getByRole('table').waitFor()
  await page.getByText(/Cargando/).waitFor({ state: 'detached' })
  check('evolution: heading focused on arrival', await focused(page))
  const rows = await page.getByRole('table').locator('tbody tr').count()
  check('evolution: the table has one row per attempt (3)', rows === 3, String(rows))
  const evolutionText = await page.locator('main').innerText()
  check('evolution: cumulative figures 0, 67 and 100', /\b0\s?%/.test(evolutionText) && /67\s?%/.test(evolutionText) && /100\s?%/.test(evolutionText))
  check('evolution: neutral change shown (100 points) and coverage 3 of 3', /100/.test(evolutionText) && /3\s*(de|\/)\s*3/.test(evolutionText), evolutionText.replace(/\s+/g, ' ').slice(0, 220))
  await audit('evolution')

  // 3. A subject the student is not enrolled in or an unknown document answers as not found.
  const unknown = await call('GET', `/subjects/${subject}/practice-evolution/${crypto.randomUUID()}`, tok)
  check('unknown document: 404 from the real server', unknown.status === 404, String(unknown.status))
  const nonGet = requests.filter((r) => !r.startsWith('GET '))
  check('the three views issued only GET requests', nonGet.length === 0, nonGet.join(';'))
  check('no uncaught page error', pageErrors.length === 0, pageErrors.join(';'))

  await browser.close()
  const failed = results.filter((r) => !r.ok)
  console.log(`SUMMARY ${results.length - failed.length} passed, ${failed.length} failed`)
  if (failed.length) process.exit(1)
}

await (phase === 'setup' ? setup() : run())
