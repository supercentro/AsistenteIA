import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse } from 'msw'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { strings } from '../lib/strings.es'
import { expectNoSeriousA11yViolations } from '../tests/a11y'
import { studentUser } from '../tests/api'
import { HISTORY_PAGE, serveHistory } from '../tests/practiceHistory'
import {
  OTHER_DOCUMENT,
  recommendations,
  serveRecommendations,
} from '../tests/practiceRecommendations'
import { SUBJECT } from '../tests/materials'
import { DOCUMENT } from '../tests/studentPractice'
import { renderApp } from '../tests/utils'

const text = strings.practiceRecommendations

function open({ fifth = 'true', fourth = 'true' } = {}) {
  vi.stubEnv('VITE_PRACTICE_QUESTIONS_ENABLED', 'true')
  vi.stubEnv('VITE_STUDENT_PRACTICE_ENABLED', 'true')
  vi.stubEnv('VITE_PRACTICE_HISTORY_ENABLED', 'true')
  vi.stubEnv('VITE_LEARNING_PROGRESS_ENABLED', fourth)
  vi.stubEnv('VITE_ADAPTIVE_RECOMMENDATIONS_ENABLED', fifth)
  return renderApp({ route: HISTORY_PAGE, session: { user: studentUser } })
}

afterEach(() => {
  vi.unstubAllEnvs()
})

async function panel() {
  return screen.findByRole('region', { name: text.title })
}

describe('what to practise next', () => {
  it('shows each kind with its figures in words, its rule and a link to the document', async () => {
    serveHistory()
    serveRecommendations()
    open()

    const section = await panel()
    const list = await within(section).findByRole('list', { name: text.listLabel })
    const items = within(list).getAllByRole('listitem')
    expect(items).toHaveLength(4)
    expect(within(items[0]!).getByText(text.reinforce('Claves', 'apunte.pdf', 2, 3))).toBeVisible()
    expect(within(items[0]!).getByText(text.rule.reinforce)).toBeVisible()
    expect(within(items[1]!).getByText(text.look('Sin tema', 'apunte.pdf', 1, 1))).toBeVisible()
    expect(within(items[2]!).getByText(text.continue('apunte.pdf', 4, 10))).toBeVisible()
    expect(within(items[3]!).getByText(text.start('guia.pdf', 6))).toBeVisible()
    expect(within(items[3]!).getByText(text.rule.start)).toBeVisible()
    expect(
      within(items[0]!).getByRole('link', { name: text.practise('apunte.pdf') }),
    ).toHaveAttribute('href', `/subjects/${SUBJECT.id}/practice/${DOCUMENT}`)
    expect(
      within(items[3]!).getByRole('link', { name: text.practise('guia.pdf') }),
    ).toHaveAttribute('href', `/subjects/${SUBJECT.id}/practice/${OTHER_DOCUMENT}`)
  })

  it('says in the rules of reinforce and look that only published questions count', () => {
    const { rule } = strings.practiceRecommendations

    expect(rule.reinforce).toContain('publicadas')
    expect(rule.look).toContain('publicadas')
  })

  it('says that few answers conclude nothing, and only for the item that has few', async () => {
    serveHistory()
    serveRecommendations()
    open()

    const list = await within(await panel()).findByRole('list', { name: text.listLabel })
    const items = within(list).getAllByRole('listitem')
    expect(await within(items[1]!).findByText(text.few)).toBeVisible()
    expect(within(items[0]!).queryByText(text.few)).toBeNull()
  })

  it('says how many are shown out of how many were found', async () => {
    serveHistory()
    serveRecommendations({ ...recommendations, total: 8 })
    open()

    expect(await screen.findByText(text.shown(4, 8))).toBeVisible()
  })

  it('states what the list is and is not, and never labels the student', async () => {
    serveHistory()
    serveRecommendations()
    open()

    const section = await panel()
    expect(within(section).getByText(text.notice)).toBeVisible()
    await within(section).findByRole('list', { name: text.listLabel })
    expect(section.textContent).not.toMatch(/nivel|débil|puntaje|ranking|nota de/i)
  })

  it('asks for a saved practice when there is none', async () => {
    serveHistory([], 0)
    serveRecommendations({ attempts: 0, total: 0, items: [] })
    open()

    expect(await screen.findByText(text.needsPractice)).toBeVisible()
  })

  it('says there is nothing to suggest when everything is in order', async () => {
    serveHistory()
    serveRecommendations({ attempts: 2, total: 0, items: [] })
    open()

    expect(await screen.findByText(text.nothing)).toBeVisible()
  })

  it('keeps the page working when the suggestions fail, and can try again', async () => {
    serveHistory()
    let calls = 0
    const state = serveRecommendations(() => {
      calls += 1
      return calls === 1
        ? HttpResponse.json({ code: 'INTERNAL_ERROR', message: 'x' }, { status: 500 })
        : HttpResponse.json(recommendations)
    })
    const user = userEvent.setup()
    open()

    expect(await screen.findByText(text.error)).toBeVisible()
    expect(
      await screen.findByRole('heading', { name: strings.practiceHistory.title }),
    ).toBeVisible()
    await user.click(screen.getByRole('button', { name: text.retry }))

    expect(await screen.findByRole('list', { name: text.listLabel })).toBeVisible()
    expect(state.requests).toHaveLength(2)
  })

  it.each([
    ['the fifth switch is off', { fifth: 'false' }],
    ['the fourth switch is off', { fourth: 'false' }],
  ])('shows nothing and asks nothing when %s', async (_name, switches) => {
    serveHistory()
    const state = serveRecommendations()
    open(switches)

    expect(
      await screen.findByRole('heading', { name: strings.practiceHistory.title }),
    ).toBeVisible()
    await waitFor(() => expect(screen.queryByRole('region', { name: text.title })).toBeNull())
    expect(state.requests).toEqual([])
  })

  it('asks again after the saved practice is deleted', async () => {
    serveHistory()
    const state = serveRecommendations()
    const user = userEvent.setup()
    open()

    await screen.findByRole('list', { name: text.listLabel })
    await user.click(
      await screen.findByRole('button', { name: strings.practiceHistory.remove.subject }),
    )
    await user.click(screen.getByRole('button', { name: strings.practiceHistory.remove.confirm }))

    await waitFor(() => expect(state.requests.length).toBeGreaterThanOrEqual(2))
  })

  it('has no serious accessibility violation', async () => {
    serveHistory()
    serveRecommendations()
    const { container } = open()

    await screen.findByRole('list', { name: text.listLabel })
    await expectNoSeriousA11yViolations(container)
  })
})
