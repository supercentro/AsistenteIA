// Evidence script of task 4.5 (Playwright MCP browser_run_code_unsafe), isolated stack on 8999/5199,
// fake model and embedder, fictitious data. TEACHER_PASSWORD and OUT are replaced before running.
async (page) => {
  const APP = 'http://localhost:5199'
  const OUT = '__OUT__'
  const log = []
  const note = (line) => log.push(line)

  // Contrast of every visible text against its real background, as the browser computed it.
  const audit = async (name) => {
    const result = await page.evaluate(() => {
      const canvas = document.createElement('canvas')
      canvas.width = canvas.height = 1
      const context = canvas.getContext('2d', { willReadFrequently: true })
      const rgba = (color) => {
        context.clearRect(0, 0, 1, 1)
        context.fillStyle = color
        context.fillRect(0, 0, 1, 1)
        return [...context.getImageData(0, 0, 1, 1).data]
      }
      const luminance = ([r, g, b]) => {
        const f = (v) => (v / 255 <= 0.04045 ? v / 255 / 12.92 : ((v / 255 + 0.055) / 1.055) ** 2.4)
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
      }
      const background = (element) => {
        for (let node = element; node; node = node.parentElement) {
          const color = rgba(getComputedStyle(node).backgroundColor)
          if (color[3] === 255) return color
        }
        return [255, 255, 255, 255]
      }
      const bad = []
      let checked = 0
      for (const element of document.querySelectorAll('body *')) {
        const text = [...element.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())
        if (!text || !element.checkVisibility() || element.closest(':disabled')) continue
        const style = getComputedStyle(element)
        const [a, b] = [luminance(rgba(style.color)), luminance(background(element))].sort((x, y) => y - x)
        const ratio = (a + 0.05) / (b + 0.05)
        const large = parseFloat(style.fontSize) >= 24 || (parseFloat(style.fontSize) >= 18.66 && +style.fontWeight >= 700)
        checked += 1
        if (ratio < (large ? 3 : 4.5)) bad.push(`${element.tagName} "${element.textContent.trim().slice(0, 30)}" ${ratio.toFixed(2)}`)
      }
      return { checked, bad }
    })
    note(`contrast ${name}: ${result.checked} texts, below minimum: ${JSON.stringify(result.bad)}`)
  }

  // Tabs through the page and reports each stop; a stop without ring or outline is flagged.
  const tabThrough = async (name, steps) => {
    const stops = []
    await page.evaluate(() => document.activeElement?.blur())
    for (let i = 0; i < steps; i += 1) {
      await page.keyboard.press('Tab')
      const stop = await page.evaluate(() => {
        const e = document.activeElement
        if (!e || e === document.body) return null
        const s = getComputedStyle(e)
        const visible = s.boxShadow !== 'none' || (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0)
        return `${e.tagName}:${(e.getAttribute('aria-label') || e.textContent || e.getAttribute('name') || e.type || '').trim().slice(0, 25)}${visible ? '' : ' [NO VISIBLE FOCUS]'}`
      })
      if (!stop) break
      stops.push(stop)
    }
    note(`tab order ${name}: ${stops.join(' | ')}`)
  }

  const shots = async (name) => {
    for (const width of [360, 768, 1280]) {
      await page.setViewportSize({ width, height: 800 })
      await page.screenshot({ path: `${OUT}/${name}-${width}.png`, fullPage: true })
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
      if (overflow > 0) note(`OVERFLOW ${name} at ${width}: ${overflow}`)
    }
    await page.setViewportSize({ width: 1280, height: 800 })
  }

  const signIn = async (email, password) => {
    await page.getByLabel('Correo electrónico').fill(email)
    await page.getByLabel('Contraseña').fill(password)
    await page.getByLabel('Contraseña').press('Enter')
  }

  await page.setViewportSize({ width: 1280, height: 800 })
  for (const name of ['register', 'privacy', 'login']) {
    await page.goto(`${APP}/${name}`)
    await page.getByRole('heading', { level: 1 }).waitFor()
    await audit(name)
    await shots(name)
  }
  await tabThrough('login', 6)

  // Student: validation error, sign in, consent with the keyboard.
  await page.getByRole('button', { name: 'Entrar' }).press('Enter')
  note(`login validation alerts: ${await page.getByRole('alert').count()}`)
  await audit('login-errors')
  await signIn('ana.prueba@example.com', 'Prueba-ficticia-2026!')
  await page.getByRole('checkbox').waitFor()
  await audit('consent')
  await shots('consent')
  await page.getByRole('checkbox').focus()
  await page.keyboard.press('Space')
  await page.getByRole('button', { name: 'Aceptar y continuar' }).press('Enter')

  await page.getByRole('link', { name: 'Preguntar sobre Biología General' }).waitFor()
  await audit('subjects-student')
  await tabThrough('subjects-student', 12)
  await shots('subjects-student')
  await page.getByRole('link', { name: 'Preguntar sobre Biología General' }).press('Enter')

  const box = page.getByRole('textbox', { name: 'Pregunta' })
  await box.waitFor()
  await box.fill('¿Qué producen las mitocondrias?')
  await page.getByRole('button', { name: 'Enviar' }).press('Enter')
  await page.getByText('Material citado en la respuesta').waitFor()
  await page.getByText('Ver fragmento').press('Enter')
  note(`focus after answer flow: ${await page.evaluate(() => document.activeElement?.textContent?.trim().slice(0, 30))}`)
  await audit('chat')
  await tabThrough('chat', 20)
  await shots('chat')

  // Preferences: collapsed, opened with the keyboard, saved.
  const summary = page.locator('details > summary').filter({ hasText: 'Cómo prefiere' })
  note(`preferences open on arrival: ${await page.locator('details:has(h2)').first().getAttribute('open')}`)
  await summary.press('Enter')
  await page.getByRole('radio', { name: 'Breve' }).check()
  await page.getByRole('button', { name: 'Guardar preferencias' }).press('Enter')
  await page.getByText(/Se guardaron sus preferencias/).waitFor()
  note(`visible primary buttons with preferences open: ${await page.locator('button.bg-accent:visible').count()}`)
  await audit('chat-preferences')
  await shots('chat-preferences')
  await page.getByRole('button', { name: 'Quitar mis preferencias de esta asignatura' }).press('Enter')
  await page.getByText(/Se quitaron sus preferencias/).waitFor()

  // Narrow screen: conversations behind the toggle; delete one with the keyboard.
  await page.setViewportSize({ width: 360, height: 800 })
  const toggle = page.getByRole('button', { name: 'Mostrar u ocultar conversaciones' })
  await toggle.press('Enter')
  await page.screenshot({ path: `${OUT}/chat-conversations-360.png`, fullPage: true })
  await page.getByRole('button', { name: /^Eliminar la conversación/ }).press('Enter')
  await audit('chat-delete-confirm')
  await page.screenshot({ path: `${OUT}/chat-delete-confirm-360.png`, fullPage: true })
  await page.getByRole('button', { name: 'Cancelar' }).press('Enter')
  await page.getByRole('button', { name: /^Eliminar la conversación/ }).press('Enter')
  await page.getByRole('group').getByRole('button', { name: /^(Eliminar|Sí)/ }).last().press('Enter')
  await page.getByText('Todavía no hay conversaciones en esta asignatura.').waitFor()
  note('conversation deleted with the keyboard at 360 px')
  await page.setViewportSize({ width: 1280, height: 800 })

  await page.getByRole('link', { name: 'Asignaturas', exact: true }).click()
  await page.getByRole('link', { name: 'Practicar con preguntas de Biología General' }).click()
  await page.getByRole('heading', { level: 1 }).waitFor()
  await page.waitForLoadState('networkidle')
  await audit('practice')
  await shots('practice')
  await page.getByRole('link', { name: 'Mi cuenta' }).click()
  await page.getByRole('heading', { level: 1 }).waitFor()
  await page.waitForLoadState('networkidle')
  await audit('account')
  await shots('account')
  await page.getByRole('button', { name: 'Cerrar sesión' }).press('Enter')

  // Teacher: the screens outside the redesign still work.
  await signIn('docente.prueba@example.com', 'TEACHER_PASSWORD')
  await page.getByRole('link', { name: 'Biología General' }).waitFor()
  await audit('subjects-teacher')
  await shots('subjects-teacher')
  await page.getByRole('link', { name: 'Biología General' }).click()
  await page.getByText('mitocondrias.txt').first().waitFor()
  await page.waitForLoadState('networkidle')
  await audit('teacher-subject')
  await shots('teacher-subject')
  await page.getByRole('link', { name: 'Mi cuenta' }).click()
  await page.getByRole('heading', { level: 1 }).waitFor()
  await page.getByRole('button', { name: 'Cerrar sesión' }).click()
  return log
}
