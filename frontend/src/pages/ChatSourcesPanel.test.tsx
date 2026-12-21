import { act, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, delay, http } from 'msw'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { strings } from '../lib/strings.es'
import { API, studentUser } from '../tests/api'
import { CHAT_PAGE, conversationItem, messageItem, serveChat, sourceItem } from '../tests/chat'
import { server } from '../tests/server'
import { renderApp } from '../tests/utils'

const text = strings.chat.sources
const list = strings.chat.conversations
const FIRST = conversationItem({ id: 'c1', last_message_preview: 'Primera conversacion' })
const SECOND = conversationItem({ id: 'c2', last_message_preview: 'Segunda conversacion' })

const answer = (number: number, extra: Parameters<typeof messageItem>[0] = {}) =>
  messageItem({
    id: `a${number}`,
    role: 'assistant',
    content: `Respuesta numero ${number} [1].`,
    attribution: 'cited',
    sources: [sourceItem({ filename: `archivo-${number}.pdf`, page_number: number })],
    ...extra,
  })

/** A viewport of 1280 px or more, or a narrower one; returns a way to resize it. */
function viewport(wide: boolean) {
  let matches = wide
  const listeners = new Set<() => void>()
  vi.stubGlobal('matchMedia', (query: string) => ({
    get matches() {
      return matches
    },
    media: query,
    addEventListener: (_: string, listener: () => void) => listeners.add(listener),
    removeEventListener: (_: string, listener: () => void) => listeners.delete(listener),
  }))
  return (next: boolean) => {
    matches = next
    act(() => listeners.forEach((listener) => listener()))
  }
}

beforeEach(() => viewport(true))
afterEach(() => vi.unstubAllGlobals())

async function open(preview = FIRST.last_message_preview) {
  renderApp({ route: CHAT_PAGE, session: { user: studentUser } })
  await userEvent.click(await screen.findByRole('button', { name: preview ?? '' }))
}

const panel = () => screen.findByRole('region', { name: text.panel })
const thread = () => screen.getByRole('log')
const choose = (number: number) => screen.getByRole('button', { name: text.show(number) })

describe('source panel from 1280 px', () => {
  it('shows the latest answer with sources, says which one and never repeats it', async () => {
    serveChat({
      conversations: [FIRST],
      messages: { c1: [answer(1), answer(2), answer(3, { sources: [] })] },
    })

    await open()

    const side = await panel()
    expect(within(side).getByText(text.of(2))).toBeVisible()
    expect(within(side).getByText('archivo-2.pdf')).toBeVisible()
    expect(screen.getAllByText('archivo-2.pdf')).toHaveLength(1)
    expect(screen.queryByText('archivo-1.pdf')).not.toBeInTheDocument()
    expect(within(thread()).queryByText(/archivo-/)).not.toBeInTheDocument()
    expect(within(side).getByText(text.note)).toBeVisible()
    expect(choose(2)).toHaveAttribute('aria-pressed', 'true')
    expect(screen.queryByRole('button', { name: text.show(3) })).not.toBeInTheDocument()
  })

  it('shows the answer chosen with the keyboard without losing the focus', async () => {
    serveChat({
      conversations: [FIRST],
      messages: { c1: [answer(1, { attribution: 'retrieved' }), answer(2)] },
    })
    await open()
    const side = await panel()

    choose(1).focus()
    await userEvent.keyboard('{Enter}')

    expect(choose(1)).toHaveFocus()
    expect(choose(1)).toHaveAttribute('aria-pressed', 'true')
    expect(within(side).getByText(text.of(1))).toBeVisible()
    expect(within(side).getByText(text.retrieved)).toBeInTheDocument()
    expect(within(side).queryByText(text.cited)).not.toBeInTheDocument()
    expect(screen.queryByText('archivo-2.pdf')).not.toBeInTheDocument()
  })

  it('shows no source and claims none when no answer has them', async () => {
    serveChat({ conversations: [FIRST], messages: { c1: [answer(1, { sources: [] })] } })

    await open()

    const side = await panel()
    expect(within(side).getByText(text.none)).toBeVisible()
    expect(within(side).queryByRole('list')).not.toBeInTheDocument()
    expect(within(side).queryByText(text.note)).not.toBeInTheDocument()
  })

  it('shows nothing of the previous conversation after changing or deleting it', async () => {
    serveChat({
      conversations: [FIRST, SECOND],
      messages: { c1: [answer(1), answer(2)], c2: [answer(7)] },
    })
    await open()
    await panel()
    await userEvent.click(choose(1))

    await userEvent.click(screen.getByRole('button', { name: 'Segunda conversacion' }))
    expect(await screen.findByText('archivo-7.pdf')).toBeVisible()
    expect(screen.queryByText('archivo-1.pdf')).not.toBeInTheDocument()

    await userEvent.click(
      screen.getByRole('button', { name: list.remove.action('Segunda conversacion') }),
    )
    await userEvent.click(screen.getByRole('button', { name: list.remove.confirm }))

    await waitFor(() => expect(screen.queryByText('archivo-7.pdf')).not.toBeInTheDocument())
    expect(within(await panel()).getByText(text.none)).toBeVisible()
  })

  it('claims nothing while the messages are still loading', async () => {
    serveChat({ conversations: [FIRST], messages: { c1: [answer(1)] } })
    server.use(
      http.get(`${API}/conversations/c1/messages`, async () => {
        await delay('infinite')
        return HttpResponse.json([])
      }),
    )

    await open()

    const side = await panel()
    expect(within(side).queryByText(text.none)).not.toBeInTheDocument()
  })

  it.each([
    ['the control that chooses an answer', () => choose(1)],
    ['a disclosure of the panel', () => screen.getByText(strings.chat.sources.retrieved)],
  ])('keeps the focus in the thread when a resize removes %s', async (_what, find) => {
    const resize = viewport(true)
    const attribution = _what === 'a disclosure of the panel' ? 'retrieved' : 'cited'
    serveChat({ conversations: [FIRST], messages: { c1: [answer(1, { attribution })] } })
    await open()
    await panel()
    find().focus()

    resize(false)

    await waitFor(() => expect(thread()).toHaveFocus())
  })

  it('never interprets a file name or a fragment', async () => {
    const source = sourceItem({ filename: '<img src=x>\u202Efdp.txt', snippet: '<b>fragmento</b>' })
    serveChat({ conversations: [FIRST], messages: { c1: [answer(1, { sources: [source] })] } })

    await open()

    const side = await panel()
    expect(within(side).getByText('<b>fragmento</b>')).toBeInTheDocument()
    expect(side.querySelector('img, b')).toBeNull()
    expect(side.querySelector('bdi')?.textContent).toContain('fdp.txt')
  })
})

describe('below 1280 px', () => {
  it('keeps every source with its message and shows no panel', async () => {
    viewport(false)
    serveChat({ conversations: [FIRST], messages: { c1: [answer(1), answer(2)] } })

    await open()

    expect(await within(await screen.findByRole('log')).findByText('archivo-2.pdf')).toBeVisible()
    expect(screen.getByText('archivo-1.pdf')).toBeVisible()
    expect(screen.queryByRole('region', { name: text.panel })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: text.show(1) })).not.toBeInTheDocument()
  })
})
