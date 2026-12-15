import { screen, within } from '@testing-library/react'
import userEvent, { type UserEvent } from '@testing-library/user-event'
import { delay, http, HttpResponse } from 'msw'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { strings } from '../lib/strings.es'
import { expectNoSeriousA11yViolations } from '../tests/a11y'
import { API, studentUser, teacherUser } from '../tests/api'
import { SUBJECT } from '../tests/materials'
import { server } from '../tests/server'
import { HISTORY_PAGE, attempt, serveHistory, serveSave } from '../tests/practiceHistory'
import { DOCUMENT, RUN_PAGE, questions, serveStudentPractice } from '../tests/studentPractice'
import { renderApp } from '../tests/utils'

const text = strings.practiceHistory
const practice = strings.studentPractice

function open(route: string, { history = 'true', user = studentUser } = {}) {
  vi.stubEnv('VITE_PRACTICE_QUESTIONS_ENABLED', 'true')
  vi.stubEnv('VITE_STUDENT_PRACTICE_ENABLED', 'true')
  vi.stubEnv('VITE_PRACTICE_HISTORY_ENABLED', history)
  return renderApp({ route, session: { user } })
}

async function answer(user: UserEvent, option: string) {
  await user.click(await screen.findByRole('radio', { name: option }))
  await user.click(screen.getByRole('button', { name: practice.check }))
}

afterEach(() => {
  vi.unstubAllEnvs()
})

describe('saving a practice', () => {
  it('sends nothing until the student saves, then only what was chosen', async () => {
    serveStudentPractice()
    const bodies = serveSave()
    const user = userEvent.setup()
    open(RUN_PAGE)

    await answer(user, 'Ordena la tabla')

    expect(screen.getByText(text.save.notice(50))).toBeVisible()
    expect(bodies).toEqual([])
    await user.click(screen.getByRole('button', { name: text.save.action }))

    expect(await screen.findByText(text.save.done(1, 2, 50))).toBeVisible()
    expect(bodies[0]!.answers).toEqual([
      { question_id: questions[0]!.id, revision: 1, selected_option: 1 },
    ])
    expect(Object.keys(bodies[0]!).sort()).toEqual(['answers', 'attempt_key'])
  })

  it('closes the practice once saved and offers to start again', async () => {
    serveStudentPractice()
    serveSave()
    const user = userEvent.setup()
    open(RUN_PAGE)
    await answer(user, 'Identifica cada fila')
    await user.click(screen.getByRole('button', { name: practice.next }))

    await user.click(screen.getByRole('button', { name: text.save.action }))

    await screen.findByText(text.save.done(1, 2, 50))
    expect(screen.getByRole('radio', { name: 'Combina filas' })).toBeDisabled()
    expect(screen.queryByRole('button', { name: text.save.action })).toBeNull()
    await user.click(screen.getByRole('button', { name: practice.restart }))
    expect(screen.queryByText(text.save.done(1, 2, 50))).toBeNull()
    expect(screen.getByRole('radio', { name: 'Identifica cada fila' })).toBeEnabled()
  })

  it('says what was skipped and that the oldest one was removed', async () => {
    serveStudentPractice()
    serveSave([{ status: 201, skipped: 2, removed: true }])
    const user = userEvent.setup()
    open(RUN_PAGE)
    await answer(user, 'Identifica cada fila')

    await user.click(screen.getByRole('button', { name: text.save.action }))

    expect(await screen.findByText(text.save.skipped(2))).toBeVisible()
    expect(screen.getByText(text.save.removedOldest(50))).toBeVisible()
  })

  it('retries with the same key and explains a change of the questions', async () => {
    serveStudentPractice()
    const bodies = serveSave([{ status: 500, code: 'INTERNAL_ERROR' }, { status: 409 }])
    const user = userEvent.setup()
    open(RUN_PAGE)
    await answer(user, 'Identifica cada fila')

    await user.click(screen.getByRole('button', { name: text.save.action }))
    expect(await screen.findByRole('alert')).toBeVisible()
    await user.click(screen.getByRole('button', { name: text.save.action }))

    expect(await screen.findByText(text.save.changed)).toBeVisible()
    expect(bodies[1]!.attempt_key).toBe(bodies[0]!.attempt_key)
  })

  it('does not let the practice change while it is being saved', async () => {
    serveStudentPractice()
    serveSave()
    server.use(
      http.post(`${API}/subjects/${SUBJECT.id}/practice/${DOCUMENT}/attempts`, async () => {
        await delay('infinite')
        return new HttpResponse(null)
      }),
    )
    const user = userEvent.setup()
    open(RUN_PAGE)
    await answer(user, 'Identifica cada fila')

    await user.click(screen.getByRole('button', { name: text.save.action }))

    expect(screen.getByRole('button', { name: practice.next })).toBeDisabled()
  })

  it('warns when it cannot tell whether it was saved', async () => {
    serveStudentPractice()
    serveSave([{ status: 503, code: 'SERVICE_UNAVAILABLE' }])
    const user = userEvent.setup()
    open(RUN_PAGE)
    await answer(user, 'Identifica cada fila')

    await user.click(screen.getByRole('button', { name: text.save.action }))

    expect(await screen.findByText(text.save.unknownOutcome)).toBeVisible()
  })

  it('warns before the oldest attempt is removed, not only after', async () => {
    serveStudentPractice()
    serveSave([{ status: 201, removed: true }])
    const requests: string[] = []
    server.use(
      http.get(`${API}/subjects/${SUBJECT.id}/practice-history`, ({ request }) => {
        requests.push(new URL(request.url).search)
        return HttpResponse.json({ items: [], total: 50 })
      }),
    )
    const user = userEvent.setup()
    open(RUN_PAGE)
    await answer(user, 'Identifica cada fila')

    expect(await screen.findByText(text.save.atLimit(50))).toBeVisible()
    expect(requests[0]).toContain(`document_id=${DOCUMENT}`)
    expect(screen.queryByRole('button', { name: text.save.action })).toBeNull()
    await user.click(screen.getByRole('button', { name: text.save.actionAtLimit }))

    expect(await screen.findByText(text.save.removedOldest(50))).toBeVisible()
  })

  it('does not warn while there is room for one more attempt', async () => {
    serveStudentPractice()
    server.use(
      http.get(`${API}/subjects/${SUBJECT.id}/practice-history`, () =>
        HttpResponse.json({ items: [], total: 49 }),
      ),
    )
    const user = userEvent.setup()
    open(RUN_PAGE)
    await answer(user, 'Identifica cada fila')

    expect(await screen.findByRole('button', { name: text.save.action })).toBeEnabled()
    expect(screen.queryByText(text.save.atLimit(50))).toBeNull()
  })

  it('offers nothing to save while the switch is off', async () => {
    serveStudentPractice()
    const user = userEvent.setup()
    open(RUN_PAGE, { history: 'false' })

    await answer(user, 'Identifica cada fila')

    expect(screen.queryByRole('button', { name: text.save.action })).toBeNull()
  })
})

describe('PracticeHistoryPage', () => {
  it('has no route while the switch is off', async () => {
    open(HISTORY_PAGE, { history: 'false' })

    expect(await screen.findByRole('heading', { name: strings.notFound.title })).toBeVisible()
  })

  it('is refused to a teacher', async () => {
    open(HISTORY_PAGE, { user: teacherUser })

    expect(await screen.findByRole('heading', { name: strings.forbidden.title })).toBeVisible()
  })

  it('keeps the accumulated figures apart from those of each attempt', async () => {
    serveHistory()
    const view = open(HISTORY_PAGE)

    const total = await screen.findByRole('region', { name: text.cumulative.title })
    expect(within(total).getByText(text.cumulative.subject(1, 4, 25))).toBeVisible()
    expect(within(total).getByText(text.cumulative.reinforce)).toBeVisible()
    expect(within(total).getByText(text.cumulative.noTopic, { exact: false })).toBeVisible()
    expect(within(total).getByText(text.cumulative.fewAnswers)).toBeVisible()
    const list = screen.getByRole('list', { name: text.listLabel })
    expect(within(list).getByText(text.result(2, 2, 100))).toBeVisible()
    expect(within(list).getByText(text.result(0, 2, 0))).toBeVisible()
    await expectNoSeriousA11yViolations(view.container)
  })

  it('says when nothing is saved and shows no percentage', async () => {
    serveHistory([], 0)
    open(HISTORY_PAGE)

    expect(await screen.findByText(text.empty)).toBeVisible()
    expect(screen.queryByText(/%/)).toBeNull()
  })

  it('compares two attempts of one document', async () => {
    serveHistory()
    const user = userEvent.setup()
    open(HISTORY_PAGE)
    const boxes = await screen.findAllByRole('checkbox')

    await user.click(boxes[0]!)
    await user.click(boxes[1]!)

    const comparison = await screen.findByRole('region', { name: text.compare.title })
    expect(within(comparison).getByText(text.compare.changes(2, 2, 0))).toBeVisible()
  })

  it('opens one attempt, showing the text only of unchanged questions', async () => {
    serveHistory()
    const user = userEvent.setup()
    open(HISTORY_PAGE)

    await user.click(
      (await screen.findAllByRole('link', { name: text.open(attempt(2, 2).created_at) }))[0]!,
    )

    expect(await screen.findByText(questions[0]!.text)).toBeVisible()
    expect(screen.getByText(text.detail.changed)).toBeVisible()
    expect(screen.queryByText(questions[1]!.text)).toBeNull()
  })

  it('deletes one attempt only after confirming', async () => {
    const state = serveHistory()
    const user = userEvent.setup()
    open(HISTORY_PAGE)
    await user.click(
      (
        await screen.findAllByRole('button', { name: text.remove.one(attempt(2, 2).created_at) })
      )[0]!,
    )
    expect(state.requests.filter((r) => r.startsWith('DELETE'))).toEqual([])

    await user.click(screen.getByRole('button', { name: text.remove.confirm }))

    expect(await screen.findByText(text.remove.done)).toBeVisible()
    expect(state.requests.filter((r) => r.startsWith('DELETE'))).toHaveLength(1)
  })

  it('deletes everything of the account from the account page, also with the switch off', async () => {
    const state = serveHistory()
    const user = userEvent.setup()
    open('/account', { history: 'false' })

    await user.click(await screen.findByRole('button', { name: text.remove.all }))
    await user.click(screen.getByRole('button', { name: text.remove.confirm }))

    expect(await screen.findByText(text.remove.done)).toBeVisible()
    expect(state.requests).toContain('DELETE /api/v1/users/me/practice-history')
  })
})
