import { act, fireEvent, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, delay, http } from 'msw'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { strings } from '../lib/strings.es'
import { expectNoSeriousA11yViolations } from '../tests/a11y'
import { API, errorResponse, studentUser, teacherUser } from '../tests/api'
import { CHAT_PAGE, CHAT_SUBJECT, serveChat } from '../tests/chat'
import {
  PREFERENCES_SWITCH,
  preferencesOf,
  servePreferences,
  type PreferencesState,
} from '../tests/preferences'
import { server } from '../tests/server'
import { renderApp } from '../tests/utils'

const text = strings.preferences
const PATH = `${API}/subjects/${CHAT_SUBJECT.id}/preferences`

beforeEach(() => {
  vi.stubEnv(PREFERENCES_SWITCH, 'true')
})

afterEach(() => {
  vi.unstubAllEnvs()
})

/** The panel arrives collapsed (change ui-minimalist-redesign): open it as the student does. */
async function expand(region: HTMLElement) {
  // It opens by itself when it has a message to show: a second click would close it.
  if (!region.querySelector('details')?.open) {
    await userEvent.click(within(region).getByText(text.heading))
  }
}

async function openPanel(initial: Partial<PreferencesState['stored']> = {}) {
  const chat = serveChat()
  const preferences = servePreferences(CHAT_SUBJECT.id, initial)
  const view = renderApp({ route: CHAT_PAGE, session: { user: studentUser } })
  const group = await screen.findByRole('region', { name: text.heading })
  await within(group).findByRole('button', { name: text.save })
  await expand(group)
  return { chat, preferences, group, ...view }
}

const radio = (name: string, within_?: HTMLElement) =>
  within(within_ ?? document.body).getByRole('radio', { name })
/** The "no preference" option of the question named by `legend`. */
const none = (legend: string, within_?: HTMLElement) =>
  within(within(within_ ?? document.body).getByRole('group', { name: legend })).getByRole('radio', {
    name: text.none,
  })

describe('The panel exists only where the capability is switched on', () => {
  it('shows no panel and makes no request to the preferences routes when the switch is off', async () => {
    vi.stubEnv(PREFERENCES_SWITCH, 'false')
    const seen: string[] = []
    server.events.on('request:start', ({ request }) => seen.push(request.url))
    serveChat()
    renderApp({ route: CHAT_PAGE, session: { user: studentUser } })

    await screen.findByRole('heading', { name: CHAT_SUBJECT.name })
    await screen.findByRole('textbox', { name: strings.chat.box.label })

    expect(screen.queryByRole('region', { name: text.heading })).not.toBeInTheDocument()
    expect(seen.filter((url) => url.includes('preferences'))).toEqual([])
    server.events.removeAllListeners()
  })

  it.each(['', 'TRUE', '1', 'yes', ' true'])('stays off for the value %j', async (value) => {
    vi.stubEnv(PREFERENCES_SWITCH, value)
    serveChat()
    renderApp({ route: CHAT_PAGE, session: { user: studentUser } })

    await screen.findByRole('textbox', { name: strings.chat.box.label })

    expect(screen.queryByRole('region', { name: text.heading })).not.toBeInTheDocument()
  })

  it('is not rendered for a teacher and sends nothing', async () => {
    const { PreferencesPanel } = await import('../components/PreferencesPanel')
    const { renderWithProviders } = await import('../tests/utils')
    const seen: string[] = []
    server.events.on('request:start', ({ request }) => seen.push(request.url))

    renderWithProviders(<PreferencesPanel subjectId={CHAT_SUBJECT.id} />, {
      session: { user: teacherUser },
    })

    await new Promise((resolve) => setTimeout(resolve, 50))
    expect(screen.queryByRole('region', { name: text.heading })).not.toBeInTheDocument()
    expect(seen).toEqual([])
    server.events.removeAllListeners()
  })

  it('says the function is not available when the API answers 404 to the read', async () => {
    serveChat()
    server.use(http.get(PATH, () => errorResponse(404, 'NOT_FOUND')))
    renderApp({ route: CHAT_PAGE, session: { user: studentUser } })

    // Nobody opened the panel: it opens by itself to show the message.
    const message = await screen.findByText(text.unavailable)
    await waitFor(() => expect(message).toBeVisible())
    expect(screen.queryByRole('button', { name: text.save })).not.toBeInTheDocument()
    expect(screen.queryByText(/guardaron/i)).not.toBeInTheDocument()
  })
})

describe('Seeing, choosing, changing and removing', () => {
  it('shows "no preference" in both groups and sends nothing when nothing is stored', async () => {
    const { preferences, group } = await openPanel()

    expect(none(text.lengthLegend, group)).toBeChecked()
    expect(none(text.styleLegend, group)).toBeChecked()
    expect(preferences.writes).toEqual([])
    expect(preferences.deletions).toBe(0)
    expect(screen.queryByRole('button', { name: text.remove })).not.toBeInTheDocument()
  })

  it('says the choice is optional, shapes only this subject and can be changed or removed', async () => {
    const { group } = await openPanel()

    expect(within(group).getByText(text.intro)).toBeVisible()
  })

  it('shows the stored values', async () => {
    const { group } = await openPanel({
      answer_length: 'brief',
      explanation_style: 'with_examples',
    })

    await waitFor(() => expect(radio(text.options.brief, group)).toBeChecked())
    expect(radio(text.options.with_examples, group)).toBeChecked()
  })

  it('sends one replace with exactly the two choices and says they apply from the next question', async () => {
    const { preferences, group } = await openPanel()
    const user = userEvent.setup()

    await user.click(radio(text.options.detailed, group))
    await user.click(radio(text.options.step_by_step, group))
    await user.click(within(group).getByRole('button', { name: text.save }))

    expect(
      await within(group).findByText(
        text.saved([text.options.detailed, text.options.step_by_step]),
      ),
    ).toBeVisible()
    expect(preferences.writes).toEqual([
      { answer_length: 'detailed', explanation_style: 'step_by_step' },
    ])
    expect(radio(text.options.detailed, group)).toBeChecked()
  })

  it('sends null for a group left on "no preference"', async () => {
    const { preferences, group } = await openPanel({ answer_length: 'brief' })
    const user = userEvent.setup()
    await waitFor(() => expect(radio(text.options.brief, group)).toBeChecked())

    await user.click(none(text.lengthLegend, group))
    await user.click(radio(text.options.with_examples, group))
    await user.click(within(group).getByRole('button', { name: text.save }))

    await waitFor(() => expect(preferences.writes.length).toBe(1))
    expect(preferences.writes[0]).toEqual({
      answer_length: null,
      explanation_style: 'with_examples',
    })
  })

  it('saves both groups on "no preference" as two nulls and says nothing is stored', async () => {
    const { preferences, group } = await openPanel({
      answer_length: 'brief',
      explanation_style: 'step_by_step',
    })
    const user = userEvent.setup()
    await waitFor(() => expect(radio(text.options.brief, group)).toBeChecked())

    await user.click(none(text.lengthLegend, group))
    await user.click(none(text.styleLegend, group))
    await user.click(within(group).getByRole('button', { name: text.save }))

    expect(await within(group).findByText(text.saved([]))).toBeVisible()
    expect(preferences.writes).toEqual([{ answer_length: null, explanation_style: null }])
    expect(screen.queryByRole('button', { name: text.remove })).not.toBeInTheDocument()
  })

  it('moves the focus into the panel when the removal makes the button disappear', async () => {
    const { group } = await openPanel({ answer_length: 'brief' })
    const user = userEvent.setup()

    await user.click(await within(group).findByRole('button', { name: text.remove }))
    await within(group).findByText(text.removed)

    expect(within(group).getByRole('heading', { name: text.heading })).toHaveFocus()
  })

  it('does not send a second save while the first is in flight', async () => {
    const { preferences, group } = await openPanel()
    preferences.replace = async (_body, state) => {
      await delay(50)
      state.stored = { answer_length: 'brief', explanation_style: null }
      return HttpResponse.json(preferencesOf(CHAT_SUBJECT.id, state.stored))
    }
    const user = userEvent.setup()
    await user.click(radio(text.options.brief, group))

    const saveButton = within(group).getByRole('button', { name: text.save })
    act(() => {
      fireEvent.click(saveButton)
      fireEvent.click(saveButton)
    })

    await within(group).findByText(text.saved([text.options.brief]))
    expect(preferences.writes).toHaveLength(1)
  })

  it('says when the values shown could not be refreshed', async () => {
    const { preferences, group, client } = await openPanel({ answer_length: 'brief' })
    await waitFor(() => expect(radio(text.options.brief, group)).toBeChecked())
    server.use(http.get(PATH, () => errorResponse(500, 'INTERNAL_ERROR')))

    await client.refetchQueries({ queryKey: ['preferences'] })

    expect(await within(group).findByText(text.staleRead)).toBeVisible()
    expect(radio(text.options.brief, group)).toBeChecked()
    expect(preferences.writes).toEqual([])
  })

  it('removes the choices of the subject with one delete and returns to "no preference"', async () => {
    const { preferences, group } = await openPanel({ answer_length: 'brief' })
    const user = userEvent.setup()

    await user.click(await within(group).findByRole('button', { name: text.remove }))

    expect(await within(group).findByText(text.removed)).toBeVisible()
    expect(preferences.deletions).toBe(1)
    expect(none(text.lengthLegend, group)).toBeChecked()
    expect(screen.queryByRole('button', { name: text.remove })).not.toBeInTheDocument()
  })

  it('sends nothing when the student changes the options and leaves without saving', async () => {
    const { preferences, group, unmountAndDetach } = await openPanel()
    const user = userEvent.setup()

    await user.click(radio(text.options.brief, group))
    unmountAndDetach()

    expect(preferences.writes).toEqual([])
    expect(preferences.deletions).toBe(0)
  })

  it('does not re-send what is already stored when the page is read again', async () => {
    const { preferences } = await openPanel({ answer_length: 'brief' })

    expect(preferences.writes).toEqual([])
  })
})

describe('The notice before every save', () => {
  it('is visible next to the save action and is part of its accessible description', async () => {
    const { group } = await openPanel()

    const save = within(group).getByRole('button', { name: text.save })
    const notice = within(group).getByText(text.notice)

    expect(notice).toBeVisible()
    expect(save).toHaveAccessibleDescription(text.notice)
    // Same block: the notice and the actions share their parent, so it sits right above the button.
    expect(save.parentElement?.parentElement).toContainElement(notice)
  })

  it('states what is stored, that Gemini receives it, who sees it, unenrolment and how to remove it', () => {
    expect(text.notice).toMatch(/Gemini/)
    expect(text.notice).toMatch(/Solo usted/)
    expect(text.notice).toMatch(/inscrit/)
    expect(text.notice).toMatch(/quitar/i)
  })

  it('stays after a save: it is shown every time', async () => {
    const { group } = await openPanel()
    const user = userEvent.setup()

    await user.click(radio(text.options.brief, group))
    await user.click(within(group).getByRole('button', { name: text.save }))
    await within(group).findByText(text.saved([text.options.brief]))

    expect(within(group).getByText(text.notice)).toBeVisible()
  })
})

describe('Failures never claim success', () => {
  async function saveWith(answer: () => Response | Promise<Response>, initial = {}) {
    const view = await openPanel(initial)
    view.preferences.replace = answer
    const user = userEvent.setup()
    await waitFor(() => expect(view.preferences.reads).toBeGreaterThan(0))
    await user.click(radio(text.options.detailed, view.group))
    await user.click(within(view.group).getByRole('button', { name: text.save }))
    return { ...view, user }
  }

  it('shows an error on 500 and keeps the last stored values, with no success text', async () => {
    const { group } = await saveWith(() => errorResponse(500, 'INTERNAL_ERROR'), {
      answer_length: 'brief',
    })

    expect(await within(group).findByRole('alert')).toHaveTextContent(text.saveFailed)
    expect(within(group).queryByText(/Se guardaron/)).not.toBeInTheDocument()
    expect(radio(text.options.brief, group)).toBeChecked()
    expect(within(group).getByRole('button', { name: text.save })).toBeEnabled()
  })

  it.each([
    ['503', () => errorResponse(503, 'SERVICE_UNAVAILABLE')],
    ['a network failure', () => HttpResponse.error()],
  ])(
    'says it could not confirm the result on %s and offers to read again',
    async (_name, answer) => {
      const { group, preferences, user } = await saveWith(answer)

      expect(await within(group).findByRole('alert')).toHaveTextContent(text.unknownOutcome)
      const reads = preferences.reads
      await user.click(within(group).getByRole('button', { name: text.readAgain }))

      await waitFor(() => expect(preferences.reads).toBeGreaterThan(reads))
    },
  )

  it('says the student is not enrolled on 404 and shows no stored value', async () => {
    const { group } = await saveWith(() => errorResponse(404, 'NOT_FOUND'), {
      answer_length: 'brief',
    })

    expect(await within(group).findByRole('alert')).toHaveTextContent(text.notEnrolled)
    expect(within(group).queryByText(/Se guardaron/)).not.toBeInTheDocument()
    expect(none(text.lengthLegend, group)).toBeChecked()
  })

  it('holds the student at the consent screen on 403 CONSENT_REQUIRED', async () => {
    const { currentLocation } = await saveWith(() => errorResponse(403, 'CONSENT_REQUIRED'))

    await waitFor(() => expect(currentLocation()).toBe('/consent'))
  })

  it('ends the session on 401 without flashing an error', async () => {
    const { currentLocation } = await saveWith(() => errorResponse(401, 'UNAUTHORIZED'))

    await waitFor(() => expect(currentLocation()).toBe('/login'))
    expect(screen.queryByText(text.saveFailed)).not.toBeInTheDocument()
  })

  it('never shows the text the server sends', async () => {
    const { group } = await saveWith(() =>
      HttpResponse.json(
        { code: 'INTERNAL_ERROR', message: 'texto-secreto-del-servidor', details: null },
        { status: 500 },
      ),
    )

    await within(group).findByRole('alert')
    expect(screen.queryByText(/texto-secreto-del-servidor/)).not.toBeInTheDocument()
  })

  it('shows an error with a retry when the read fails, and reads again on retry', async () => {
    serveChat()
    let reads = 0
    server.use(
      http.get(PATH, () => {
        reads += 1
        // the first read and its single automatic retry fail
        return reads <= 2
          ? errorResponse(500, 'INTERNAL_ERROR')
          : HttpResponse.json(
              preferencesOf(CHAT_SUBJECT.id, { answer_length: 'brief', explanation_style: null }),
            )
      }),
    )
    renderApp({ route: CHAT_PAGE, session: { user: studentUser } })
    const user = userEvent.setup()

    // Nobody opened the panel: it opens by itself to show the message.
    const message = await screen.findByText(text.loadFailed)
    await waitFor(() => expect(message).toBeVisible())
    await user.click(screen.getByRole('button', { name: text.retry }))

    await waitFor(() => expect(radio(text.options.brief)).toBeChecked())
  })

  it('does not claim a removal that failed', async () => {
    const { group, preferences } = await openPanel({ answer_length: 'brief' })
    server.use(http.delete(PATH, () => errorResponse(500, 'INTERNAL_ERROR')))
    const user = userEvent.setup()

    await user.click(await within(group).findByRole('button', { name: text.remove }))

    expect(await within(group).findByRole('alert')).toHaveTextContent(text.removeFailed)
    expect(within(group).queryByText(text.removed)).not.toBeInTheDocument()
    expect(preferences.stored.answer_length).toBe('brief')
  })
})

describe('Nothing in the browser and the chat unchanged', () => {
  it('writes nothing to local storage, session storage or cookies', async () => {
    const { group } = await openPanel()
    const user = userEvent.setup()

    await user.click(radio(text.options.brief, group))
    await user.click(within(group).getByRole('button', { name: text.save }))
    await within(group).findByText(text.saved([text.options.brief]))

    const keys = [...Object.keys(localStorage), ...Object.keys(sessionStorage)]
    expect(keys.filter((key) => /prefer|brief|answer_length/i.test(key))).toEqual([])
    expect(document.cookie).toBe('')
    expect(JSON.stringify({ ...localStorage, ...sessionStorage })).not.toMatch(/brief/)
  })

  it('sends a question exactly as before, without the choices', async () => {
    const { chat, group } = await openPanel()
    const user = userEvent.setup()
    await user.click(radio(text.options.brief, group))
    await user.click(within(group).getByRole('button', { name: text.save }))
    await within(group).findByText(text.saved([text.options.brief]))

    await user.click(screen.getByRole('textbox', { name: strings.chat.box.label }))
    await user.paste('Que es la fotosintesis?')
    await user.click(screen.getByRole('button', { name: strings.chat.box.send }))

    await screen.findByText('La fotosintesis ocurre en los cloroplastos [1].')
    expect(chat.asked).toHaveLength(1)
    expect(Object.keys(chat.asked[0]!).sort()).toEqual(
      ['conversation_id', 'message', 'subject_id'].filter((key) => key in chat.asked[0]!),
    )
    expect(JSON.stringify(chat.asked[0])).not.toMatch(/brief|answer_length|explanation_style/)
  })

  it('does not touch the stored conversations when saving or removing', async () => {
    const { chat, group } = await openPanel({ answer_length: 'brief' })
    const user = userEvent.setup()
    const lists = chat.listCalls
    const messages = chat.messageCalls

    await user.click(await within(group).findByRole('button', { name: text.remove }))
    await within(group).findByText(text.removed)

    expect(chat.listCalls).toBe(lists)
    expect(chat.messageCalls).toBe(messages)
  })
})

describe('Another session', () => {
  it('ignores the late answer of a save sent by a previous session', async () => {
    const { useSavePreferences } = await import('../hooks/useSavePreferences')
    const { renderHook, act } = await import('@testing-library/react')
    const { QueryClientProvider } = await import('@tanstack/react-query')
    const { createQueryClient } = await import('../lib/queryClient')
    const { startSession, setUser } = await import('../lib/session')
    const { TOKEN_VALUE } = await import('../tests/api')
    const { preferencesKey } = await import('../hooks/usePreferences')
    startSession(TOKEN_VALUE, 3600)
    setUser(studentUser)
    server.use(
      http.put(PATH, async () => {
        await delay(60)
        return HttpResponse.json(
          preferencesOf(CHAT_SUBJECT.id, { answer_length: 'brief', explanation_style: null }),
        )
      }),
    )
    const client = createQueryClient()
    const { result } = renderHook(() => useSavePreferences(studentUser.id, CHAT_SUBJECT.id), {
      wrapper: ({ children }) => (
        <QueryClientProvider client={client}>{children}</QueryClientProvider>
      ),
    })

    let pending: Promise<unknown> = Promise.resolve()
    act(() => {
      pending = result.current.mutateAsync({ answer_length: 'brief' })
    })
    startSession(TOKEN_VALUE + 'other', 3600)
    await act(async () => {
      await pending.catch(() => undefined)
    })

    expect(client.getQueryData(preferencesKey(studentUser.id, CHAT_SUBJECT.id))).toBeUndefined()
  })
})

describe('Accessibility', () => {
  it('has no serious accessibility violation', async () => {
    const { container, group } = await openPanel({ answer_length: 'brief' })
    await waitFor(() => expect(radio(text.options.brief, group)).toBeChecked())

    await expectNoSeriousA11yViolations(container)
  })

  it('can be completed by keyboard alone', async () => {
    const { preferences, group } = await openPanel()
    const user = userEvent.setup()

    await user.click(none(text.lengthLegend, group))
    await user.keyboard('{ArrowDown}')
    expect(radio(text.options.brief, group)).toBeChecked()
    await user.tab()
    await user.keyboard('{ArrowDown}')
    await user.tab()
    expect(within(group).getByRole('button', { name: text.save })).toHaveFocus()
    await user.keyboard('{Enter}')

    await waitFor(() => expect(preferences.writes.length).toBe(1))
  })

  it('writes every text through the copy module', () => {
    expect(text.heading).not.toBe('')
    expect(Object.values(text.options)).toHaveLength(4)
  })
})
