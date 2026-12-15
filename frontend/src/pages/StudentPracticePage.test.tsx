import { screen, within } from '@testing-library/react'
import userEvent, { type UserEvent } from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { strings } from '../lib/strings.es'
import { expectNoSeriousA11yViolations } from '../tests/a11y'
import { API, studentUser, subject, teacherUser, unconsentedStudent } from '../tests/api'
import { SUBJECT } from '../tests/materials'
import { server } from '../tests/server'
import { LIST_PAGE, RUN_PAGE, questions, serveStudentPractice } from '../tests/studentPractice'
import { renderApp } from '../tests/utils'

const text = strings.studentPractice

function open(route = RUN_PAGE, user = studentUser, flags = ['true', 'true']) {
  vi.stubEnv('VITE_PRACTICE_QUESTIONS_ENABLED', flags[0])
  vi.stubEnv('VITE_STUDENT_PRACTICE_ENABLED', flags[1])
  return renderApp({ route, session: { user } })
}

async function answer(user: UserEvent, option: string) {
  await user.click(await screen.findByRole('radio', { name: option }))
  await user.click(screen.getByRole('button', { name: text.check }))
}

const summary = () => screen.getByRole('region', { name: text.summary.title })

afterEach(() => {
  vi.unstubAllEnvs()
})

describe('StudentPracticePage', () => {
  it.each([
    ['false', 'false'],
    ['true', 'false'],
    ['false', 'true'],
  ])('has no route unless both switches are on (%s, %s)', async (bank, student) => {
    open(LIST_PAGE, studentUser, [bank, student])

    expect(await screen.findByRole('heading', { name: strings.notFound.title })).toBeVisible()
  })

  it('is refused to a teacher', async () => {
    open(LIST_PAGE, teacherUser)

    expect(await screen.findByRole('heading', { name: strings.forbidden.title })).toBeVisible()
  })

  it('sends a student without consent to the consent screen and reads nothing', async () => {
    const state = serveStudentPractice()
    const view = open(RUN_PAGE, unconsentedStudent)

    await screen.findByRole('heading', { level: 1 })
    expect(view.currentLocation()).toBe('/consent')
    expect(state.requests).toEqual([])
  })

  it('returns to the consent screen when the server says the consent is missing', async () => {
    serveStudentPractice(questions, { status: 403, code: 'CONSENT_REQUIRED' })
    const view = open()

    await vi.waitFor(() => expect(view.currentLocation()).toBe('/consent'))
  })

  it('is linked from the subject of a student only while the switches are on', async () => {
    server.use(http.get(`${API}/subjects`, () => HttpResponse.json([subject()])))
    server.use(http.get(`${API}/conversations`, () => HttpResponse.json([])))
    open('/subjects')

    const link = await screen.findByRole('link', { name: text.link(subject().name) })

    expect(link).toHaveAttribute('href', `/subjects/${subject().id}/practice`)
  })

  it('has no link while student practice is off', async () => {
    server.use(http.get(`${API}/subjects`, () => HttpResponse.json([subject()])))
    server.use(http.get(`${API}/conversations`, () => HttpResponse.json([])))
    open('/subjects', studentUser, ['true', 'false'])

    await screen.findByRole('link', { name: strings.chat.openChat(subject().name) })
    expect(screen.queryByRole('link', { name: text.link(subject().name) })).not.toBeInTheDocument()
  })

  it('lists the documents with published questions', async () => {
    serveStudentPractice()
    const { container } = open(LIST_PAGE)

    const link = await screen.findByRole('link', { name: text.document('apunte.pdf') })

    expect(link).toHaveAttribute(
      'href',
      `/subjects/${SUBJECT.id}/practice/${RUN_PAGE.split('/').pop()}`,
    )
    expect(screen.getByText(text.count(2))).toBeVisible()
    expect(screen.getByText(text.notice)).toBeVisible()
    await expectNoSeriousA11yViolations(container)
  })

  it('says when nothing is published', async () => {
    serveStudentPractice([])
    open(LIST_PAGE)

    expect(await screen.findByText(text.empty)).toBeVisible()
  })

  it('checks an answer without any request and shows the explanation and the source', async () => {
    const state = serveStudentPractice()
    const user = userEvent.setup()
    const { container } = open()
    await screen.findByRole('radio', { name: 'Ordena la tabla' })
    const before = state.requests.length

    await answer(user, 'Ordena la tabla')

    expect(screen.getByRole('status')).toHaveTextContent(text.wrong('Identifica cada fila'))
    expect(screen.getByText('Identifica de forma única cada fila.')).toBeVisible()
    expect(screen.getAllByText('La clave primaria identifica cada fila.')[0]).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: 'Ordena la tabla' })).toBeDisabled()
    expect(state.requests).toHaveLength(before)
    await expectNoSeriousA11yViolations(container)
  })

  it('asks for an option before checking', async () => {
    serveStudentPractice()
    open()

    expect(await screen.findByRole('button', { name: text.check })).toBeDisabled()
    expect(screen.queryByRole('region', { name: text.summary.title })).not.toBeInTheDocument()
  })

  it('shows the figures, the topics and the material of the wrong answers, and starts again', async () => {
    serveStudentPractice()
    const user = userEvent.setup()
    open()

    await answer(user, 'Ordena la tabla')
    expect(within(summary()).getByText(text.summary.answered(1))).toBeVisible()
    await user.click(screen.getByRole('button', { name: text.next }))
    await answer(user, 'Combina filas')

    const region = summary()
    expect(within(region).getByText(text.summary.answered(2))).toBeVisible()
    expect(within(region).getByText(text.summary.right(1))).toBeVisible()
    expect(within(region).getByText(text.summary.wrong(1))).toBeVisible()
    expect(within(region).getByText(text.summary.percent(50))).toBeVisible()
    expect(within(region).getByText(text.summary.topic('Claves', 1, 3, 1, 1))).toBeVisible()
    expect(within(region).getByText(text.summary.fewAnswers)).toBeVisible()
    expect(within(region).getByText('La clave primaria identifica cada fila.')).toBeVisible()
    expect(within(region).queryByText('JOIN combina filas.')).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: text.next })).not.toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: text.restart }))

    expect(screen.queryByRole('region', { name: text.summary.title })).not.toBeInTheDocument()
    expect(screen.getByRole('radio', { name: 'Ordena la tabla' })).not.toBeChecked()
  })

  it('suggests nothing when every answer is right', async () => {
    serveStudentPractice()
    const user = userEvent.setup()
    open()

    await answer(user, 'Identifica cada fila')

    expect(within(summary()).getByText(text.summary.nothingToReview)).toBeVisible()
  })

  it('works with the keyboard and keeps the focus on the next step', async () => {
    serveStudentPractice()
    const user = userEvent.setup()
    open()
    const first = await screen.findByRole('radio', { name: 'Identifica cada fila' })

    first.focus()
    await user.keyboard(' ')
    await user.keyboard('{Enter}')

    expect(screen.getByRole('button', { name: text.next })).toHaveFocus()
    await user.keyboard('{Enter}')
    expect(screen.getByRole('group', { name: /JOIN/ })).toBeVisible()
    expect(screen.getByRole('heading', { name: text.heading(2, 2) })).toHaveFocus()
  })

  it('does not restart with a second Enter on the last question', async () => {
    serveStudentPractice(questions.slice(0, 1))
    const user = userEvent.setup()
    open()
    const option = await screen.findByRole('radio', { name: 'Identifica cada fila' })

    option.focus()
    await user.keyboard(' ')
    await user.keyboard('{Enter}')
    await user.keyboard('{Enter}')

    expect(within(summary()).getByText(text.summary.answered(1))).toBeVisible()
    expect(screen.getByRole('heading', { name: text.summary.title })).toHaveFocus()
  })

  it('says there are too few answers only when there are fewer than three', async () => {
    const same = ['b1', 'b2', 'b3'].map((id) => ({ ...questions[0]!, id }))
    serveStudentPractice(same)
    const user = userEvent.setup()
    open()

    await answer(user, 'Ordena la tabla')
    expect(within(summary()).getByText(text.summary.fewAnswers)).toBeVisible()
    await user.click(screen.getByRole('button', { name: text.next }))
    await answer(user, 'Identifica cada fila')
    await user.click(screen.getByRole('button', { name: text.next }))
    await answer(user, 'Identifica cada fila')

    expect(within(summary()).getByText(text.summary.look)).toBeVisible()
    expect(within(summary()).queryByText(text.summary.fewAnswers)).not.toBeInTheDocument()
  })

  it('forgets the answers on leaving and reads again on return', async () => {
    const state = serveStudentPractice()
    const user = userEvent.setup()
    open()
    await answer(user, 'Ordena la tabla')

    await user.click(screen.getByRole('link', { name: text.back }))
    await user.click(await screen.findByRole('link', { name: text.document('apunte.pdf') }))

    expect(await screen.findByRole('radio', { name: 'Ordena la tabla' })).not.toBeChecked()
    expect(screen.queryByRole('region', { name: text.summary.title })).not.toBeInTheDocument()
    expect(state.requests.filter((url) => url.endsWith(RUN_PAGE.split('/').pop()!))).toHaveLength(2)
  })

  it('explains a subject that is no longer available without naming a document', async () => {
    serveStudentPractice(questions, { status: 404, code: 'NOT_FOUND' })
    open(LIST_PAGE)

    const heading = await screen.findByRole('heading', { name: text.unavailable.title })

    expect(heading).toHaveFocus()
    expect(screen.getByText(text.unavailable.subject)).toBeVisible()
    expect(screen.queryByText(text.unavailable.body)).not.toBeInTheDocument()
  })

  it('shows markup and links as plain text', async () => {
    serveStudentPractice(questions.slice(1))
    const { container } = open()

    expect(await screen.findByText('¿Qué hace <b>JOIN</b>?')).toBeVisible()
    expect(container.querySelector('b')).toBeNull()
    expect(screen.queryByRole('link', { name: /ejemplo/ })).not.toBeInTheDocument()
  })

  it('explains a document that is no longer available', async () => {
    serveStudentPractice(questions, { status: 404, code: 'NOT_FOUND' })
    open()

    expect(await screen.findByRole('heading', { name: text.unavailable.title })).toBeVisible()
  })
})
