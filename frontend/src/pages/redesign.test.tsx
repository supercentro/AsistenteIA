import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, delay, http } from 'msw'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { strings } from '../lib/strings.es'
import { API, errorResponse, handlers, studentUser, subject, teacherUser } from '../tests/api'
import {
  CHAT_PAGE,
  CHAT_SUBJECT,
  conversationItem,
  messageItem,
  serveChat,
  type ChatState,
} from '../tests/chat'
import { PREFERENCES_SWITCH, servePreferences } from '../tests/preferences'
import { server } from '../tests/server'
import { renderApp } from '../tests/utils'

const list = strings.chat.conversations

afterEach(() => {
  vi.unstubAllEnvs()
})

/** The controls of the screen that are styled as the primary action. */
const primaries = () => Array.from(document.querySelectorAll('button.bg-accent, a.bg-accent'))

describe('signed-in frame', () => {
  it('marks the current section and keeps the destinations of the role', async () => {
    server.use(handlers.subjects([]))
    renderApp({ route: '/subjects', session: { user: studentUser } })

    const nav = await screen.findByRole('navigation', { name: strings.nav.label })
    const current = within(nav).getByRole('link', { name: strings.nav.subjects })
    expect(current).toHaveAttribute('aria-current', 'page')
    expect(current).toHaveClass('min-h-11', 'aria-[current=page]:bg-accent-soft')
    expect(
      within(nav)
        .getAllByRole('link')
        .map((link) => link.getAttribute('href')),
    ).toEqual(['/subjects', '/account'])
  })
})

describe('subject list: at most one primary action', () => {
  it('has none for a student, whose chat link looks like a secondary button', async () => {
    server.use(handlers.subjects([subject(), subject({ id: 'b', name: 'Historia' })]))
    renderApp({ route: '/subjects', session: { user: studentUser } })

    const link = await screen.findByRole('link', { name: strings.chat.openChat('Algebra') })
    expect(link).toHaveClass('min-h-11', 'bg-surface')
    expect(primaries()).toEqual([])
  })

  it('has only the create button for a teacher', async () => {
    server.use(handlers.subjects([subject()]))
    renderApp({ route: '/subjects', session: { user: teacherUser } })

    await screen.findByRole('link', { name: 'Algebra' })
    expect(primaries()).toEqual([
      screen.getByRole('button', { name: strings.subjects.create.submit }),
    ])
  })
})

describe('chat page: preferences', () => {
  it('are collapsed on arrival and leave "send" as the only primary action', async () => {
    vi.stubEnv(PREFERENCES_SWITCH, 'true')
    serveChat()
    const preferences = servePreferences(CHAT_SUBJECT.id)
    renderApp({ route: CHAT_PAGE, session: { user: studentUser } })

    const region = await screen.findByRole('region', { name: strings.preferences.heading })
    const save = await within(region).findByRole('button', { name: strings.preferences.save })
    const details = region.querySelector('details')
    expect(details).not.toBeNull()
    expect(details).not.toHaveAttribute('open')
    const summary = details?.querySelector('summary') as HTMLElement
    expect(summary).toHaveTextContent(strings.preferences.heading)

    await userEvent.click(summary)

    expect(details).toHaveAttribute('open')
    expect(save).toHaveClass('bg-surface')
    expect(primaries()).toEqual([screen.getByRole('button', { name: strings.chat.box.send })])
    expect(preferences.writes).toEqual([])
  })
})

describe('chat page: conversation list on narrow screens', () => {
  const FIRST = conversationItem()

  async function open(): Promise<{ chat: ChatState; toggle: HTMLElement; panel: HTMLElement }> {
    const chat = serveChat({
      conversations: [FIRST],
      messages: { [FIRST.id]: [messageItem()] },
    })
    renderApp({ route: CHAT_PAGE, session: { user: studentUser } })
    const toggle = await screen.findByRole('button', { name: list.toggle })
    const panel = document.getElementById(toggle.getAttribute('aria-controls') ?? '') as HTMLElement
    return { chat, toggle, panel }
  }

  const choose = () => screen.findByRole('button', { name: FIRST.last_message_preview as string })

  it('starts collapsed, expands and keeps the focus on the control', async () => {
    const { toggle, panel } = await open()
    expect(toggle).toHaveAttribute('aria-expanded', 'false')
    expect(toggle).toHaveClass('md:hidden')
    expect(panel).toHaveClass('hidden', 'md:flex')

    toggle.focus()
    await userEvent.keyboard('{Enter}')

    expect(toggle).toHaveAttribute('aria-expanded', 'true')
    expect(panel).not.toHaveClass('hidden')
    expect(toggle).toHaveFocus()
  })

  it.each([
    ['choosing a conversation', choose],
    ['starting a new one', () => screen.findByRole('button', { name: list.new })],
  ])('collapses on %s and moves the focus to the control', async (_name, find) => {
    const { toggle } = await open()
    await userEvent.click(toggle)

    await userEvent.click(await find())

    expect(toggle).toHaveAttribute('aria-expanded', 'false')
    expect(toggle).toHaveFocus()
  })

  it('leaves the focus on the chosen conversation when it was never collapsed', async () => {
    await open()
    const button = await choose()

    await userEvent.click(button)

    expect(button).toHaveFocus()
  })

  it('keeps the conversations disabled while a question is pending', async () => {
    const { chat, toggle } = await open()
    chat.ask = async () => {
      await delay('infinite')
      return HttpResponse.json({})
    }
    await userEvent.type(screen.getByRole('textbox', { name: strings.chat.box.label }), 'Hola')
    await userEvent.click(screen.getByRole('button', { name: strings.chat.box.send }))
    await userEvent.click(toggle)

    expect(await choose()).toBeDisabled()
    expect(screen.getByRole('button', { name: list.new })).toBeDisabled()
  })
})

/** A server answer that waits until the test releases it. */
function held() {
  let release = () => {}
  const released = new Promise<void>((resolve) => {
    release = resolve
  })
  return { released, release: () => release() }
}

describe('chat page: what must not stay hidden', () => {
  const panelOf = (heading: HTMLElement) => heading.parentElement as HTMLElement
  const listHeading = () => screen.findByRole('heading', { name: list.heading })

  it.each([
    ['empty', () => HttpResponse.json([]), list.empty],
    ['failed', () => errorResponse(400, 'BAD_REQUEST'), strings.states.retry],
  ])('shows the %s state of the list without a collapse control', async (_name, reply, shown) => {
    serveChat()
    server.use(http.get(`${API}/conversations`, reply))
    renderApp({ route: CHAT_PAGE, session: { user: studentUser } })

    expect(await screen.findByText(shown)).toBeInTheDocument()
    expect(panelOf(await listHeading())).not.toHaveClass('hidden')
    expect(screen.queryByRole('button', { name: list.toggle })).not.toBeInTheDocument()
  })

  it('expands the list when a deletion fails after it was collapsed', async () => {
    const first = conversationItem()
    serveChat({ conversations: [first] })
    const answer = held()
    server.use(
      http.delete(`${API}/conversations/:id`, async () => {
        await answer.released
        return errorResponse(500, 'INTERNAL_ERROR')
      }),
    )
    renderApp({ route: CHAT_PAGE, session: { user: studentUser } })
    const toggle = await screen.findByRole('button', { name: list.toggle })
    const preview = first.last_message_preview as string
    await userEvent.click(toggle)
    await userEvent.click(screen.getByRole('button', { name: list.remove.action(preview) }))
    await userEvent.click(screen.getByRole('button', { name: list.remove.confirm }))
    await userEvent.click(toggle)
    expect(toggle).toHaveAttribute('aria-expanded', 'false')

    answer.release()
    await screen.findByRole('alert')

    expect(toggle).toHaveAttribute('aria-expanded', 'true')
  })

  it('expands the list and focuses its heading when the conversation was already gone', async () => {
    const first = conversationItem()
    serveChat({ conversations: [first] })
    const answer = held()
    server.use(
      http.delete(`${API}/conversations/:id`, async () => {
        await answer.released
        return errorResponse(404, 'NOT_FOUND')
      }),
    )
    renderApp({ route: CHAT_PAGE, session: { user: studentUser } })
    const toggle = await screen.findByRole('button', { name: list.toggle })
    const preview = first.last_message_preview as string
    await userEvent.click(toggle)
    await userEvent.click(screen.getByRole('button', { name: list.remove.action(preview) }))
    await userEvent.click(screen.getByRole('button', { name: list.remove.confirm }))
    await userEvent.click(toggle)

    answer.release()

    const heading = screen.getByRole('heading', { name: list.heading })
    await vi.waitFor(() => expect(heading).toHaveFocus())
    expect(toggle).toHaveAttribute('aria-expanded', 'true')
  })

  it.each([
    ['the read fails', 'read'],
    ['a save ends', 'save'],
  ])('opens the preferences panel when %s while collapsed', async (_name, kind) => {
    vi.stubEnv(PREFERENCES_SWITCH, 'true')
    serveChat()
    servePreferences(CHAT_SUBJECT.id)
    const path = `${API}/subjects/${CHAT_SUBJECT.id}/preferences`
    const answer = held()
    if (kind === 'read') server.use(http.get(path, () => errorResponse(400, 'X')))
    if (kind === 'save') {
      server.use(
        http.put(path, async () => {
          await answer.released
          return errorResponse(500, 'INTERNAL_ERROR')
        }),
      )
    }
    renderApp({ route: CHAT_PAGE, session: { user: studentUser } })
    const region = await screen.findByRole('region', { name: strings.preferences.heading })
    const details = region.querySelector('details') as HTMLDetailsElement
    if (kind === 'save') {
      const save = await within(region).findByRole('button', { name: strings.preferences.save })
      await userEvent.click(within(region).getByText(strings.preferences.heading))
      await userEvent.click(save)
      await userEvent.click(within(region).getByText(strings.preferences.heading))
      expect(details.open).toBe(false)
      answer.release()
    }

    await vi.waitFor(() => expect(details.open).toBe(true))
  })
})
