import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { strings } from '../lib/strings.es'
import { expectNoSeriousA11yViolations } from '../tests/a11y'
import { studentUser, teacherUser } from '../tests/api'
import { MATERIALS_PAGE, pdf, serveSubject } from '../tests/materials'
import { PRACTICE_PAGE, question, serveBank } from '../tests/practice'
import { renderApp } from '../tests/utils'

const text = strings.practice

function open(user = teacherUser, flag = 'true') {
  vi.stubEnv('VITE_PRACTICE_QUESTIONS_ENABLED', flag)
  return renderApp({ route: PRACTICE_PAGE, session: { user } })
}

afterEach(() => {
  vi.unstubAllEnvs()
})

describe('PracticeQuestionsPage', () => {
  it('has no route while the switch is off', async () => {
    open(teacherUser, 'false')

    expect(await screen.findByRole('heading', { name: strings.notFound.title })).toBeVisible()
  })

  it('is refused to a student', async () => {
    open(studentUser)

    expect(await screen.findByRole('heading', { name: strings.forbidden.title })).toBeVisible()
    expect(screen.queryByRole('button', { name: text.generate })).not.toBeInTheDocument()
  })

  it('says that students see the published questions while their practice is on', async () => {
    serveBank()
    vi.stubEnv('VITE_STUDENT_PRACTICE_ENABLED', 'true')
    open()

    expect(await screen.findByText(text.noticeStudents)).toBeVisible()
    expect(screen.queryByText(text.notice)).not.toBeInTheDocument()
  })

  it('warns about the data and generates drafts with the chosen count and topic', async () => {
    const state = serveBank({
      topics: [{ id: 'topic-1', title: 'Claves', start_page: 1, end_page: 4 }],
    })
    state.discarded = 2
    const user = userEvent.setup()
    const { container } = open()

    expect(await screen.findByText(text.notice)).toBeVisible()
    expect(screen.getByText(text.empty)).toBeVisible()
    await user.selectOptions(screen.getByLabelText(text.count), '3')
    await user.selectOptions(within(screen.getByRole('main')).getByLabelText(text.topic), 'topic-1')
    await user.click(screen.getByRole('button', { name: text.generate }))

    expect(await screen.findByText(text.generated(1, 2, 0))).toBeVisible()
    expect(screen.getByText(/por no cumplir las reglas o por exceder la cantidad: 2/)).toBeVisible()
    expect(state.generations).toEqual([{ count: 3, topic_id: 'topic-1' }])
    expect(screen.getByText(text.states.draft)).toBeVisible()
    await expectNoSeriousA11yViolations(container)
  })

  it('says how many questions were left out because the bank already held them', async () => {
    const state = serveBank()
    state.duplicates = 3
    const user = userEvent.setup()
    open()

    await user.click(await screen.findByRole('button', { name: text.generate }))

    expect(
      await screen.findByText(/No se agregaron porque ya estaban en el banco: 3\./),
    ).toBeVisible()
  })

  it('says nothing about duplicates when there are none', async () => {
    serveBank()
    const user = userEvent.setup()
    open()

    await user.click(await screen.findByRole('button', { name: text.generate }))

    expect(await screen.findByText(/Borradores generados: 1\./)).toBeVisible()
    expect(screen.queryByText(/ya estaban en el banco/)).not.toBeInTheDocument()
  })

  it('shows what a teacher needs to review a question', async () => {
    serveBank({
      items: [question({ topic: { title: 'Claves', start_page: 1, end_page: 4 } })],
    })
    open()

    expect(await screen.findByText('¿Qué es una clave primaria?')).toBeVisible()
    const correct = screen.getByText('Identifica cada fila').closest('li') as HTMLElement
    expect(within(correct).getByText(text.correct)).toBeVisible()
    expect(screen.getByText('La clave primaria identifica cada fila.')).toBeInTheDocument()
    expect(screen.getByText(text.fromTopic('Claves', 1, 4))).toBeVisible()
  })

  it('renders model text as plain text', async () => {
    serveBank({ items: [question({ text: '<img src=x onerror=alert(1)> **no**' })] })
    const { container } = open()

    expect(await screen.findByText('<img src=x onerror=alert(1)> **no**')).toBeVisible()
    expect(container.querySelector('img')).toBeNull()
  })

  it('publishes and withdraws a question', async () => {
    serveBank({ items: [question()] })
    const user = userEvent.setup()
    open()

    await user.click(await screen.findByRole('button', { name: text.publish(1) }))
    expect(await screen.findByText(text.states.published)).toBeVisible()
    await user.click(screen.getByRole('button', { name: text.unpublish(1) }))
    expect(await screen.findByText(text.states.draft)).toBeVisible()
  })

  it('edits a question, which returns to draft', async () => {
    const state = serveBank({ items: [question({ state: 'published' })] })
    const user = userEvent.setup()
    open()

    await user.click(await screen.findByRole('button', { name: text.edit(1) }))
    const field = screen.getByLabelText(text.fieldText)
    await user.clear(field)
    await user.type(field, 'Texto revisado')
    await user.click(screen.getByLabelText(text.markCorrect(2)))
    await user.click(screen.getByRole('button', { name: text.save }))

    expect(await screen.findByText('Texto revisado')).toBeVisible()
    expect(screen.getByText(text.states.draft)).toBeVisible()
    expect(state.edits[0]).toMatchObject({ revision: 1, correct_option: 1 })
  })

  it('does not send an edit with an empty field', async () => {
    const state = serveBank({ items: [question()] })
    const user = userEvent.setup()
    open()

    await user.click(await screen.findByRole('button', { name: text.edit(1) }))
    await user.clear(screen.getByLabelText(text.option(3)))
    await user.click(screen.getByRole('button', { name: text.save }))

    expect(screen.getByRole('alert')).toHaveTextContent(text.errors.incomplete)
    expect(state.edits).toHaveLength(0)
  })

  it('deletes after a confirmation, with the revision that was read', async () => {
    const state = serveBank({ items: [question({ revision: 4 })] })
    const user = userEvent.setup()
    open()

    await user.click(await screen.findByRole('button', { name: text.remove.action(1) }))
    await user.click(screen.getByRole('button', { name: text.remove.confirm }))

    expect(await screen.findByText(text.empty)).toBeVisible()
    expect(state.deletions).toEqual(['4'])
  })

  it.each([
    [409, 'CONFLICT', 'not_ready', text.errors.not_ready],
    [409, 'CONFLICT', 'no_material', text.errors.no_material],
    [409, 'CONFLICT', 'limit_reached', text.errors.limit_reached],
    [502, 'LLM_INVALID_OUTPUT', undefined, text.errors.invalidOutput],
    [502, 'LLM_BLOCKED', undefined, text.errors.blocked],
  ])('explains a refused generation (%s %s %s)', async (status, code, reason, message) => {
    const state = serveBank()
    state.fail = { status, code, reason }
    const user = userEvent.setup()
    open()

    await user.click(await screen.findByRole('button', { name: text.generate }))

    expect(await screen.findByRole('alert')).toHaveTextContent(message)
    expect(screen.queryByText('server text')).not.toBeInTheDocument()
  })

  it('shows the current text in an open form after a reload', async () => {
    const state = serveBank({ items: [question()] })
    const user = userEvent.setup()
    open()

    await user.click(await screen.findByRole('button', { name: text.edit(1) }))
    state.bank = { ...state.bank, items: [question({ text: 'Cambiado fuera', revision: 2 })] }
    state.fail = { status: 409, code: 'CONFLICT', reason: 'stale' }
    await user.click(screen.getByRole('button', { name: text.save }))
    await user.click(await screen.findByRole('button', { name: text.reload }))

    expect(await screen.findByDisplayValue('Cambiado fuera')).toBeVisible()
  })

  it('keeps Save disabled while a generation is in flight', async () => {
    const state = serveBank({ items: [question()] })
    let release = () => {}
    state.hold = new Promise<void>((resolve) => {
      release = resolve
    })
    const user = userEvent.setup()
    open()

    await user.click(await screen.findByRole('button', { name: text.edit(1) }))
    await user.click(screen.getByRole('button', { name: text.generate }))

    expect(screen.getByRole('button', { name: text.save })).toBeDisabled()
    release()
  })

  it('shows a draft once when the bank was read before the generation answered', async () => {
    const state = serveBank()
    let release = () => {}
    state.hold = new Promise<void>((resolve) => {
      release = resolve
    })
    const user = userEvent.setup()
    const { client } = open()

    await user.click(await screen.findByRole('button', { name: text.generate }))
    // What coming back to the page does while the answer is still on its way.
    await client.refetchQueries({ queryKey: ['practice-questions'] })
    expect(await screen.findByText('¿Qué es una clave primaria?')).toBeVisible()
    release()

    expect(await screen.findByText(text.generated(1, 0, 0))).toBeVisible()
    expect(screen.getAllByText('¿Qué es una clave primaria?')).toHaveLength(1)
  })

  it('reads the bank again after a failed generation', async () => {
    const state = serveBank()
    state.fail = { status: 502, code: 'LLM_UNAVAILABLE' }
    const user = userEvent.setup()
    open()

    await screen.findByRole('button', { name: text.generate })
    // Stored by the server although the answer was lost.
    state.bank = { ...state.bank, items: [question()] }
    await user.click(screen.getByRole('button', { name: text.generate }))

    expect(await screen.findByText('¿Qué es una clave primaria?')).toBeVisible()
  })

  it('offers to reload when the question changed elsewhere', async () => {
    const state = serveBank({ items: [question()] })
    const user = userEvent.setup()
    open()

    await screen.findByRole('button', { name: text.publish(1) })
    state.fail = { status: 409, code: 'CONFLICT', reason: 'stale' }
    await user.click(screen.getByRole('button', { name: text.publish(1) }))

    expect(await screen.findByRole('alert')).toHaveTextContent(text.errors.stale)
    state.fail = null
    await user.click(screen.getByRole('button', { name: text.reload }))
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })
})

describe('link from the material to its questions', () => {
  const documents = [
    pdf({ filename: 'listo.pdf' }),
    pdf({ id: 'pending', filename: 'pendiente.pdf', status: 'pending' }),
  ]
  const link = (name: string) => screen.queryByRole('link', { name: text.documentLink(name) })

  it('is offered for a ready document only', async () => {
    serveSubject(documents)
    vi.stubEnv('VITE_PRACTICE_QUESTIONS_ENABLED', 'true')
    renderApp({ route: MATERIALS_PAGE, session: { user: teacherUser } })

    expect(await screen.findByRole('link', { name: text.documentLink('listo.pdf') })).toBeVisible()
    expect(link('pendiente.pdf')).not.toBeInTheDocument()
  })

  it('is absent while the switch is off', async () => {
    serveSubject(documents)
    vi.stubEnv('VITE_PRACTICE_QUESTIONS_ENABLED', 'TRUE')
    renderApp({ route: MATERIALS_PAGE, session: { user: teacherUser } })

    expect(await screen.findByText('listo.pdf')).toBeVisible()
    expect(link('listo.pdf')).not.toBeInTheDocument()
  })
})
