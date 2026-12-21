import { fireEvent, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { describe, expect, it, vi } from 'vitest'
import { strings } from '../lib/strings.es'
import { API, documentItem, errorResponse, studentUser, teacherUser } from '../tests/api'
import { MATERIALS_PAGE, SUBJECT, SUBJECT_PAGE, serveSubject } from '../tests/materials'
import { PRACTICE_PAGE, serveBank } from '../tests/practice'
import { server } from '../tests/server'
import { EDITOR_PAGE, serveDocumentTopics } from '../tests/topics'
import { renderApp } from '../tests/utils'

const text = strings.materials
const file = (name: string) => new File(['contenido ficticio'], name, { type: 'text/plain' })
const teacher = () => renderApp({ route: MATERIALS_PAGE, session: { user: teacherUser } })
const title = () => screen.findByRole('heading', { level: 1, name: text.title })
const dropArea = () => screen.getByText(text.upload.dropHint).closest('[data-drop-area]') as Element
const drop = (...files: File[]) =>
  fireEvent.drop(dropArea(), { dataTransfer: { files, types: ['Files'] } })

describe('materials screen', () => {
  it('shows the owner the subject, its documents and the upload control', async () => {
    serveSubject([documentItem()])
    teacher()

    expect(await title()).toBeVisible()
    expect(within(screen.getByRole('main')).getByText(SUBJECT.name)).toBeVisible()
    expect(await screen.findByText('apuntes.pdf')).toBeVisible()
    expect(screen.getByLabelText(text.upload.fileLabel)).toBeVisible()
    expect(screen.getByRole('link', { name: text.backToSubject })).toHaveAttribute(
      'href',
      SUBJECT_PAGE,
    )
    expect(screen.queryByText(strings.enrollments.heading)).not.toBeInTheDocument()
  })

  it.each([
    ['practice questions', PRACTICE_PAGE, serveBank],
    ['document topics', EDITOR_PAGE, serveDocumentTopics],
  ])('is where the %s screen goes back to', async (_screen, route, serve) => {
    vi.stubEnv('VITE_PRACTICE_QUESTIONS_ENABLED', 'true')
    vi.stubEnv('VITE_TEACHER_ACTIVITY_ENABLED', 'true')
    vi.stubEnv('VITE_TEACHER_TOPICS_ENABLED', 'true')
    serveSubject([documentItem()])
    serve()
    renderApp({ route, session: { user: teacherUser } })

    expect(await screen.findByRole('link', { name: text.backToList })).toHaveAttribute(
      'href',
      MATERIALS_PAGE,
    )
    vi.unstubAllEnvs()
  })

  it('is linked from the subject page, which no longer lists the documents', async () => {
    const state = serveSubject([documentItem()])
    renderApp({ route: SUBJECT_PAGE, session: { user: teacherUser } })

    const link = await screen.findByRole('link', { name: text.open })
    expect(screen.queryByText('apuntes.pdf')).not.toBeInTheDocument()
    expect(state.listCalls).toBe(0)
    await userEvent.click(link)

    expect(await screen.findByText('apuntes.pdf')).toBeVisible()
  })

  it.each(['subject', 'documents'])('answers an unknown %s with the same view', async (which) => {
    serveSubject()
    const path = which === 'subject' ? '' : '/documents'
    server.use(
      http.get(`${API}/subjects/${SUBJECT.id}${path}`, () => errorResponse(404, 'NOT_FOUND')),
    )
    teacher()

    expect(await screen.findByRole('heading', { name: text.notFound.title })).toBeVisible()
  })

  it('does not ask anything about the subject for a student', async () => {
    const state = serveSubject()
    renderApp({ route: MATERIALS_PAGE, session: { user: studentUser } })

    expect(await screen.findByRole('heading', { name: strings.forbidden.title })).toBeVisible()
    expect(state.subjectCalls + state.listCalls).toBe(0)
  })

  it('sends an anonymous visitor to sign in', async () => {
    const { currentLocation } = renderApp({ route: MATERIALS_PAGE })

    await screen.findByLabelText(strings.auth.login.email)
    expect(currentLocation()).toBe('/login')
    expect(screen.getByTestId('location')).toHaveAttribute('data-from', MATERIALS_PAGE)
  })

  it('shows loading, then an error with retry', async () => {
    serveSubject()
    let fail = () => {}
    const released = new Promise<void>((resolve) => {
      fail = resolve
    })
    server.use(
      http.get(`${API}/subjects/${SUBJECT.id}/documents`, async () => {
        await released
        return errorResponse(500, 'INTERNAL_ERROR')
      }),
    )
    teacher()

    expect(await screen.findByText(text.documents.loading)).toBeVisible()
    fail()

    expect(
      await screen.findByRole('button', { name: strings.states.retry }, { timeout: 5000 }),
    ).toBeVisible()
  })

  it('selects a dropped file and sends it only on submit', async () => {
    serveSubject()
    const posted = vi.fn()
    server.use(
      http.post(`${API}/subjects/${SUBJECT.id}/documents`, () => {
        posted()
        return HttpResponse.json(documentItem({ status: 'pending' }), { status: 202 })
      }),
    )
    teacher()
    await title()

    drop(file('apunte.txt'))

    expect(screen.getByText(text.upload.selected('apunte.txt'))).toBeVisible()
    expect(posted).not.toHaveBeenCalled()
    await userEvent.click(screen.getByRole('button', { name: text.upload.submit }))
    expect(await screen.findByText(strings.materials.status.pending)).toBeVisible()
    expect(posted).toHaveBeenCalledOnce()
    expect(screen.queryByText(text.upload.selected('apunte.txt'))).not.toBeInTheDocument()
  })

  it('takes none of several dropped files and says why', async () => {
    serveSubject()
    teacher()
    await title()
    drop(file('uno.txt'))

    drop(file('dos.txt'), file('tres.txt'))

    expect(screen.getByRole('alert')).toHaveTextContent(text.upload.oneAtATime)
    expect(screen.queryByText(/uno\.txt|dos\.txt|tres\.txt/)).not.toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: text.upload.submit }))
    expect(screen.getByText(text.upload.noFile)).toBeVisible()
  })

  it('stops the browser from opening a file dropped outside the area, only on this screen', async () => {
    serveSubject()
    const { unmount } = teacher()
    await title()
    const transfer = { types: ['Files'], files: [file('fuera.txt')] }
    const prevented = (type: 'dragOver' | 'drop') =>
      !fireEvent[type](document.body, { dataTransfer: transfer })

    expect(prevented('dragOver')).toBe(true)
    expect(prevented('drop')).toBe(true)
    expect(screen.queryByText(text.upload.selected('fuera.txt'))).not.toBeInTheDocument()
    // Dragged text keeps the default behaviour.
    expect(fireEvent.drop(document.body, { dataTransfer: { types: ['text/plain'] } })).toBe(true)

    unmount()
    expect(prevented('drop')).toBe(false)
  })
})
