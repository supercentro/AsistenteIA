import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { strings } from '../lib/strings.es'
import { THEME_STORAGE_KEY } from '../lib/theme'
import { handlers, studentUser, teacherUser, unconsentedStudent } from '../tests/api'
import { server } from '../tests/server'
import { renderApp } from '../tests/utils'

const selector = () => screen.findByRole('combobox', { name: strings.theme.label })
const selected = () => screen.getByRole<HTMLOptionElement>('option', { selected: true }).textContent

describe('theme selector', () => {
  it.each(['/login', '/register', '/privacy', '/does-not-exist'])(
    'is offered without a session on %s',
    async (route) => {
      renderApp({ route })

      expect(await selector()).toBeVisible()
      expect(screen.getAllByRole('option').map((option) => option.textContent)).toEqual([
        strings.theme.system,
        strings.theme.light,
        strings.theme.dark,
      ])
      expect(selected()).toBe(strings.theme.system)
    },
  )

  it.each([
    ['a student', studentUser, '/subjects'],
    ['a teacher', teacherUser, '/subjects'],
    ['a student held for consent', unconsentedStudent, '/consent'],
  ])('is offered to %s, once', async (_who, user, route) => {
    server.use(handlers.subjects([]))
    renderApp({ route, session: { user } })

    expect(await selector()).toBeVisible()
    expect(screen.getAllByRole('combobox', { name: strings.theme.label })).toHaveLength(1)
  })

  it('changes the theme with the keyboard or a pointer without losing what was typed', async () => {
    renderApp({ route: '/login' })
    const select = await selector()
    const email = screen.getByLabelText(strings.auth.login.email)
    await userEvent.type(email, 'ana@example.com')

    await userEvent.selectOptions(select, strings.theme.dark)

    expect(document.documentElement.dataset.theme).toBe('dark')
    expect(localStorage.getItem(THEME_STORAGE_KEY)).toBe('dark')
    expect(selected()).toBe(strings.theme.dark)
    expect(email).toHaveValue('ana@example.com')

    await userEvent.selectOptions(select, strings.theme.system)

    expect(document.documentElement.dataset.theme).toBeUndefined()
    expect(localStorage.length).toBe(0)
  })
})
