import { focusManager, onlineManager } from '@tanstack/react-query'
import { act, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HttpResponse, http } from 'msw'
import { Link, Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { axe } from 'vitest-axe'
import { strings } from '../lib/strings.es'
import { expectNoSeriousA11yViolations } from '../tests/a11y'
import { API, errorResponse, studentUser, teacherUser } from '../tests/api'
import { SUBJECT, SUBJECT_PAGE, serveSubject } from '../tests/materials'
import { server } from '../tests/server'
import { signal, signals } from '../tests/signals'
import { ranked, ranking } from '../tests/topics'
import { renderApp, renderWithProviders } from '../tests/utils'
import type { LearningSignalsResponse, TopicRankingResponse } from '../types/api'
import TeacherRecommendationsPage from './TeacherRecommendationsPage'

const text = strings.recommendations
const material = strings.topics.ranking
const owner = { user: teacherUser }
const PAGE = `/subjects/${SUBJECT.id}/activity/recommendations`
const BASE = `${API}/subjects/${SUBJECT.id}/activity`

function flags(activity?: string, topics?: string, learning?: string, view?: string) {
  vi.stubEnv('VITE_TEACHER_ACTIVITY_ENABLED', activity)
  vi.stubEnv('VITE_TEACHER_TOPICS_ENABLED', topics)
  vi.stubEnv('VITE_TEACHER_SIGNALS_ENABLED', learning)
  vi.stubEnv('VITE_TEACHER_RECOMMENDATIONS_ENABLED', view)
}
const flagsOn = () => flags('true', 'true', 'true', 'true')

afterEach(() => {
  vi.unstubAllEnvs()
})

/** The shared fixtures describe the second topic differently; a real backend cannot. */
function sameMaterial(): LearningSignalsResponse {
  const [first, second] = signals().topics
  return signals({ topics: [first!, { ...second!, end_page: 9 }] })
}

/** Any impact; colour contrast needs a real browser and is checked by the Playwright spec. */
async function expectNoViolations(container: Element): Promise<void> {
  const results = await axe(container, { rules: { 'color-contrast': { enabled: false } } })
  expect(results.violations.map((violation) => violation.id)).toEqual([])
}

type Reply<T> = T | number

/** Serves both sources and records every request the page makes to the activity routes. */
function serve(
  topics: Reply<TopicRankingResponse>[] = [ranking()],
  difficulty: Reply<LearningSignalsResponse>[] = [sameMaterial()],
) {
  const requests: string[] = []
  const answer = <T extends object>(replies: Reply<T>[], used: number) => {
    const reply = replies[Math.min(used, replies.length - 1)]!
    return typeof reply === 'number'
      ? errorResponse(reply, 'SERVICE_UNAVAILABLE')
      : HttpResponse.json(reply)
  }
  let read = 0
  let signalled = 0
  server.use(
    http.get(`${BASE}/topics`, ({ request }) => {
      requests.push(`${request.method} topics${new URL(request.url).search}`)
      return answer(topics, read++)
    }),
    http.get(`${BASE}/signals`, ({ request }) => {
      requests.push(`${request.method} signals${new URL(request.url).search}`)
      return answer(difficulty, signalled++)
    }),
  )
  return requests
}

const region = (name: string) => screen.getByRole('region', { name })

async function open(requests = serve()) {
  flagsOn()
  const view = renderApp({ route: PAGE, session: owner })
  await screen.findByRole('heading', { level: 1, name: text.title })
  return { ...view, requests }
}

/** Everything the view must say, with or without suggestions. */
function expectStatements() {
  for (const statement of [
    text.experimental,
    text.decision,
    text.interest,
    text.counted,
    text.absence(5),
    text.limits,
    text.anonymity,
  ]) {
    expect(screen.getByText(statement)).toBeVisible()
  }
  expect(screen.getByRole('link', { name: strings.signals.link })).toHaveAttribute(
    'href',
    `/subjects/${SUBJECT.id}/activity/signals`,
  )
}

describe('TeacherRecommendationsPage - the owner', () => {
  it('shows each kind in its own section with its evidence and its practice', async () => {
    const { container } = await open()

    const deepen = region(text.deepenHeading)
    expect(within(deepen).getAllByRole('listitem')).toHaveLength(2)
    const first = within(deepen).getAllByRole('listitem')[0]!
    expect(first).toHaveTextContent('Modelo relacional')
    expect(first).toHaveTextContent('unidad-1.pdf')
    expect(first).toHaveTextContent(material.pages(1, 4))
    expect(first).toHaveTextContent(material.since('05/01/2026'))
    expect(first).toHaveTextContent(text.deepenText)
    expect(first).toHaveTextContent(text.deepenEvidence(20))
    expect(first).toHaveTextContent(text.practiceInterest(1, 4))

    const reinforce = region(text.reinforceHeading)
    const listed = within(reinforce).getAllByRole('listitem')[0]!
    expect(listed).toHaveTextContent(text.reinforceText)
    expect(listed).toHaveTextContent(text.reinforceEvidence(13, 6))
    expect(listed).toHaveTextContent(text.practiceDifficulty(1, 4))
    expect(listed).toHaveTextContent(material.since('05/01/2026'))
    expect(screen.getByText(strings.activity.window('05/01/2026', '29/03/2026'))).toBeVisible()
    expectStatements()
    await expectNoSeriousA11yViolations(container)
  })

  it('keeps a topic of both sources as two suggestions that are not merged', async () => {
    await open(serve([ranking({ topics: [ranked()] })], [signals({ topics: [signal()] })]))

    const deepen = region(text.deepenHeading)
    const reinforce = region(text.reinforceHeading)
    expect(deepen).not.toHaveTextContent(text.reinforceEvidence(13, 6))
    expect(reinforce).not.toHaveTextContent(text.deepenEvidence(20))
    expect(within(deepen).getAllByRole('listitem')).toHaveLength(1)
    expect(within(reinforce).getAllByRole('listitem')).toHaveLength(1)
  })

  it('writes the deepening suggestion the same with and without the signal', async () => {
    const first = await open(serve([ranking()], [signals({ topics: [] })]))
    const without = region(text.deepenHeading).textContent
    first.unmountAndDetach()

    await open(serve([ranking()], [sameMaterial()]))

    expect(region(text.deepenHeading).textContent).toBe(without)
  })

  it('lists by document and page and draws no score, number or alarm', async () => {
    const later = ranked({
      topic_id: '00000000-0000-4000-8000-000000000009',
      title: 'Segundo',
      filename: 'unidad-2.pdf',
      answers: 99,
    })
    const { container } = await open(serve([ranking({ topics: [later, ranked()] })]))

    const items = within(region(text.deepenHeading)).getAllByRole('listitem')
    expect(items[0]).toHaveTextContent('Modelo relacional')
    expect(items[1]).toHaveTextContent('Segundo')
    expect(container.querySelector('ol, meter, progress, [data-bar]')).toBeNull()
    expect(container.querySelector('[class*="red-"], [class*="amber-"]')).toBeNull()
    expect(container.textContent).not.toContain('%')
  })

  it('has no control that records, sends or applies a suggestion', async () => {
    await open()

    expect(screen.queryByRole('checkbox')).toBeNull()
    expect(screen.queryByRole('textbox')).toBeNull()
    const main = screen.getByRole('main')
    expect(within(main).queryByRole('button')).toBeNull()
    expect(
      within(main)
        .getAllByRole('link')
        .map((link) => link.getAttribute('href')),
      // The two of the breadcrumb and the one to the signals: nothing that acts on a suggestion.
    ).toEqual(['/subjects', `/subjects/${SUBJECT.id}`, `/subjects/${SUBJECT.id}/activity/signals`])
  })

  it('reads each source once, without parameters, and writes nothing', async () => {
    const { requests } = await open()

    expect([...requests].sort()).toEqual(['GET signals', 'GET topics'])
  })

  it('names the documents left out with their reason', async () => {
    const left = {
      documents_without_topics: [
        { document_id: 'd1', filename: 'notas.md', reason: 'no_pages' as const },
      ],
      restarted_documents: [
        { document_id: 'd2', filename: 'unidad-9.pdf', counting_from: '2026-02-02' },
      ],
    }
    await open(serve([ranking(left)], [signals({ ...left, topics: [] })]))

    expect(screen.getByText('notas.md')).toBeVisible()
    expect(screen.getByText(material.reasons.no_pages)).toBeVisible()
    expect(screen.getByText(material.restartedItem('unidad-9.pdf', '02/02/2026'))).toBeVisible()
  })

  it('shows a hostile title and file name as text', async () => {
    const hostile = '<img src=x onerror=alert(1)>'
    const { container } = await open(
      serve(
        [ranking({ topics: [ranked({ title: hostile, filename: hostile })] })],
        [signals({ topics: [signal({ title: hostile, filename: hostile })] })],
      ),
    )

    expect(container.querySelector('img')).toBeNull()
    expect(screen.getAllByText(hostile).length).toBeGreaterThan(0)
  })
})

describe('TeacherRecommendationsPage - nothing to suggest', () => {
  it('says that an empty reinforce section is not "nothing to review"', async () => {
    await open(serve([ranking()], [signals({ topics: [] })]))

    expect(within(region(text.reinforceHeading)).getByText(text.noReinforce)).toBeVisible()
    expect(text.noReinforce).toMatch(/no significa que no haya/i)
    expectStatements()
  })

  it('says when nothing reaches the ranking', async () => {
    await open(serve([ranking({ topics: [] })], [sameMaterial()]))

    expect(within(region(text.deepenHeading)).getByText(material.nothingToShow)).toBeVisible()
    expectStatements()
  })

  it('explains where topics come from when there is none', async () => {
    await open(
      serve(
        [ranking({ topics_defined: 0, topics: [] })],
        [signals({ topics_defined: 0, topics: [] })],
      ),
    )

    expect(screen.getByText(material.noTopics)).toBeVisible()
    expect(screen.queryByRole('region', { name: text.deepenHeading })).toBeNull()
  })

  it('says that there is no whole week and suggests nothing', async () => {
    const window = {
      start: '2026-03-30',
      end: '2026-03-29',
      granularity: 'week',
      weeks: 0,
    } as const
    await open(serve([ranking({ window, topics: [] })], [signals({ window, topics: [] })]))

    expect(screen.getByText(strings.activity.noWeeks)).toBeVisible()
    expect(screen.queryByRole('region', { name: text.deepenHeading })).toBeNull()
  })
})

describe('TeacherRecommendationsPage - two reads', () => {
  it('shows nothing when the windows differ and reads both again on retry', async () => {
    flagsOn()
    const other = signals({
      window: { start: '2026-01-12', end: '2026-04-05', granularity: 'week', weeks: 12 },
    })
    const requests = serve([ranking()], [other, sameMaterial()])
    renderApp({ route: PAGE, session: owner })

    expect(await screen.findByText(text.changed)).toBeVisible()
    expect(screen.queryByText(text.deepenText)).toBeNull()

    await userEvent.click(screen.getByRole('button', { name: strings.states.retry }))

    expect(await screen.findByRole('region', { name: text.deepenHeading })).toBeVisible()
    expect(requests).toHaveLength(4)
  })

  it.each([
    ['the ranking', [503, ranking()], [sameMaterial()]],
    ['the signals', [ranking()], [503, sameMaterial()]],
  ] as const)(
    'shows nothing when %s fails and retries both together',
    async (_, topics, difficulty) => {
      flagsOn()
      const requests = serve([...topics], [...difficulty])
      renderApp({ route: PAGE, session: owner })

      const retry = await screen.findByRole('button', { name: strings.states.retry })
      expect(screen.queryByText(text.deepenText)).toBeNull()
      expect(screen.queryByText(text.reinforceText)).toBeNull()
      const before = requests.length

      await userEvent.click(retry)

      expect(await screen.findByRole('region', { name: text.deepenHeading })).toBeVisible()
      expect(requests.slice(before).sort()).toEqual(['GET signals', 'GET topics'])
    },
  )

  it.each([
    ['ranking', [404], [sameMaterial()]],
    ['signals', [ranking()], [404]],
  ] as const)(
    'is not available when the %s answers 404, with no half view',
    async (_, topics, difficulty) => {
      flagsOn()
      serve([...topics], [...difficulty])
      renderApp({ route: PAGE, session: owner })

      expect(await screen.findByText(strings.materials.notFound.title)).toBeVisible()
      expect(screen.queryByText(text.deepenText)).toBeNull()
      expect(screen.queryByText(text.reinforceText)).toBeNull()
    },
  )

  it('shows the forbidden page when a source refuses', async () => {
    flagsOn()
    serve([ranking()], [403])
    renderApp({ route: PAGE, session: owner })

    expect(await screen.findByText(strings.forbidden.title)).toBeVisible()
    expect(screen.queryByText(text.deepenText)).toBeNull()
  })

  it('ends the session when it expired', async () => {
    flagsOn()
    serve([401], [sameMaterial()])
    const view = renderApp({ route: PAGE, session: owner })

    await waitFor(() => expect(view.currentLocation()).toBe('/login'))
    expect(screen.queryByText(text.deepenText)).toBeNull()
  })

  it('never shows one subject for another', async () => {
    flagsOn()
    serve()
    const other = '00000000-0000-4000-8000-0000000000ff'
    server.use(
      http.get(`${API}/subjects/${other}/activity/topics`, () => errorResponse(404, 'NOT_FOUND')),
      http.get(`${API}/subjects/${other}/activity/signals`, () => errorResponse(404, 'NOT_FOUND')),
    )
    renderWithProviders(
      <>
        <Link to={`/subjects/${other}/activity/recommendations`}>otra</Link>
        <Routes>
          <Route
            path="/subjects/:subjectId/activity/recommendations"
            element={<TeacherRecommendationsPage />}
          />
        </Routes>
      </>,
      { route: PAGE, session: owner },
    )
    expect((await screen.findAllByText('Modelo relacional')).length).toBeGreaterThan(0)

    await userEvent.click(screen.getByRole('link', { name: 'otra' }))

    expect(await screen.findByText(strings.materials.notFound.title)).toBeVisible()
    expect(screen.queryByText('Modelo relacional')).toBeNull()
  })

  it('reads both again when the teacher leaves and comes back in the same session', async () => {
    flagsOn()
    const requests = serve()
    serveSubject()
    renderApp({ route: SUBJECT_PAGE, session: owner })

    await userEvent.click(await screen.findByRole('link', { name: text.link }))
    await screen.findByRole('region', { name: text.deepenHeading })
    const crumbs = screen.getByRole('navigation', { name: strings.nav.breadcrumb })
    await userEvent.click(within(crumbs).getByRole('link', { name: SUBJECT.name }))
    await userEvent.click(await screen.findByRole('link', { name: text.link }))
    await screen.findByRole('region', { name: text.deepenHeading })

    expect([...requests].sort()).toEqual(['GET signals', 'GET signals', 'GET topics', 'GET topics'])
  })

  it('shares no response with the view of topics worth reviewing', async () => {
    const { requests } = await open()
    await screen.findByRole('region', { name: text.deepenHeading })

    await userEvent.click(screen.getByRole('link', { name: strings.signals.link }))
    await screen.findByRole('table', { name: strings.signals.caption })

    expect(requests.filter((request) => request === 'GET signals')).toHaveLength(2)
  })

  it('composes nothing while one of the two reads is still in flight', async () => {
    flagsOn()
    let release = () => {}
    let reads = 0
    server.use(
      http.get(`${BASE}/topics`, async () => {
        reads += 1
        if (reads > 1) await new Promise<void>((resolve) => (release = resolve))
        return HttpResponse.json(ranking())
      }),
      http.get(`${BASE}/signals`, () =>
        reads > 1 ? HttpResponse.json(sameMaterial()) : errorResponse(503, 'SERVICE_UNAVAILABLE'),
      ),
    )
    renderApp({ route: PAGE, session: owner })

    await userEvent.click(await screen.findByRole('button', { name: strings.states.retry }))
    await waitFor(() => expect(reads).toBe(2))
    // the new signals have arrived; the new ranking has not, and the old one must not stand in
    await new Promise((resolve) => setTimeout(resolve, 100))

    expect(screen.getByText(text.loading)).toBeInTheDocument()
    expect(screen.queryByText(text.reinforceText)).toBeNull()

    release()
    expect(await screen.findByRole('region', { name: text.deepenHeading })).toBeVisible()
  })
})

describe('TeacherRecommendationsPage - who and when', () => {
  it('sends no request for a student', async () => {
    flagsOn()
    const requests = serve()
    renderApp({ route: PAGE, session: { user: studentUser } })

    expect(await screen.findByText(strings.forbidden.title)).toBeVisible()
    expect(requests).toEqual([])
  })

  it('sends a visitor without a session to sign in', async () => {
    flagsOn()
    const requests = serve()
    const view = renderApp({ route: PAGE })

    await waitFor(() => expect(view.currentLocation()).toBe('/login'))
    expect(requests).toEqual([])
  })

  it.each([
    ['view off', ['true', 'true', 'true', undefined]],
    ['view not exactly true', ['true', 'true', 'true', 'TRUE']],
    ['signals off', ['true', 'true', undefined, 'true']],
    ['topics off', ['true', undefined, 'true', 'true']],
    ['activity off', [undefined, 'true', 'true', 'true']],
  ] as const)('has no page and no request with the %s', async (_, values) => {
    flags(...values)
    const requests = serve()
    renderApp({ route: PAGE, session: owner })

    expect(await screen.findByText(strings.notFound.title)).toBeVisible()
    expect(requests).toEqual([])
  })

  it('adds one link to the subject page only when it is on', async () => {
    flagsOn()
    serveSubject()
    const view = renderApp({ route: SUBJECT_PAGE, session: owner })

    expect(await screen.findByRole('link', { name: text.link })).toHaveAttribute('href', PAGE)
    view.unmountAndDetach()

    flags('true', 'true', 'true', undefined)
    renderApp({ route: SUBJECT_PAGE, session: owner })
    await screen.findByRole('link', { name: strings.signals.link })
    expect(screen.queryByRole('link', { name: text.link })).toBeNull()
  })

  it('adds exactly one link to the subject page', async () => {
    serveSubject()
    const hrefs = async () => {
      const view = renderApp({ route: SUBJECT_PAGE, session: owner })
      await screen.findByRole('link', { name: strings.signals.link })
      const found = within(screen.getByRole('main'))
        .getAllByRole('link')
        .map((link) => link.getAttribute('href'))
      view.unmountAndDetach()
      return found
    }
    flags('true', 'true', 'true', undefined)
    const off = await hrefs()
    flagsOn()
    const on = await hrefs()

    expect(on.filter((href) => !off.includes(href))).toEqual([PAGE])
    expect(on).toHaveLength(off.length + 1)
  })

  it('reaches the view by keyboard and focuses its heading', async () => {
    flagsOn()
    serve()
    serveSubject()
    renderApp({ route: SUBJECT_PAGE, session: owner })
    const link = await screen.findByRole('link', { name: text.link })

    link.focus()
    await userEvent.keyboard('{Enter}')

    const heading = await screen.findByRole('heading', { level: 1, name: text.title })
    await waitFor(() => expect(heading).toHaveFocus())
  })
})

describe('TeacherRecommendationsPage - what the review asked to prove', () => {
  it('has no accessibility violation of any impact with suggestions', async () => {
    const { container } = await open()
    await screen.findByRole('region', { name: text.deepenHeading })

    await expectNoViolations(container)
  })

  const noWeek = { start: '2026-03-30', end: '2026-03-29', granularity: 'week', weeks: 0 } as const
  const left = {
    documents_without_topics: [
      { document_id: 'd1', filename: 'notas.md', reason: 'no_pages' as const },
    ],
  }

  afterEach(() => {
    vi.useRealTimers()
    focusManager.setFocused(undefined)
    onlineManager.setOnline(true)
  })

  it.each([
    ['no topic defined', { topics_defined: 0 }],
    ['no whole week', { window: noWeek }],
  ])('keeps every statement and the left-out documents with %s', async (_, change) => {
    await open(
      serve(
        [ranking({ ...change, ...left, topics: [] })],
        [signals({ ...change, ...left, topics: [] })],
      ),
    )

    for (const statement of [
      text.experimental,
      text.decision,
      text.absence(5),
      text.limits,
      text.anonymity,
    ]) {
      expect(screen.getByText(statement)).toBeVisible()
    }
    expect(screen.getByText('notas.md')).toBeVisible()
  })

  it('adds nothing to a deepening suggestion beyond its own figures', async () => {
    await open(serve([ranking({ topics: [ranked()] })], [signals({ topics: [] })]))

    const card = within(region(text.deepenHeading)).getByRole('listitem')

    expect(card.textContent).toBe(
      [
        'Modelo relacional',
        `unidad-1.pdf · ${material.pages(1, 4)} · ${material.since('05/01/2026')}`,
        text.deepenText,
        text.deepenEvidence(20),
        text.practiceInterest(1, 4),
      ].join(''),
    )
  })

  it('shows nothing from the ranking as absent from reinforcement', async () => {
    await open(serve([ranking({ topics: [] })], [sameMaterial()]))

    expect(region(text.deepenHeading)).not.toHaveTextContent('Modelo relacional')
    expect(region(text.reinforceHeading)).toHaveTextContent('Modelo relacional')
  })

  it('does not read again by time, focus or reconnection', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const { requests } = await open()
    await screen.findByRole('region', { name: text.deepenHeading })

    await act(async () => {
      await vi.advanceTimersByTimeAsync(10 * 60_000)
      focusManager.setFocused(false)
      focusManager.setFocused(true)
      onlineManager.setOnline(false)
      onlineManager.setOnline(true)
      await vi.advanceTimersByTimeAsync(1000)
    })

    expect(requests).toHaveLength(2)
  })

  it('keeps loading, not failing, while the browser is offline', async () => {
    flagsOn()
    const requests = serve()
    onlineManager.setOnline(false)
    renderApp({ route: PAGE, session: owner })

    expect(await screen.findByText(text.loading)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: strings.states.retry })).toBeNull()
    expect(requests).toEqual([])
    await expectNoViolations(document.body.querySelector('main')!)

    act(() => onlineManager.setOnline(true))

    expect(await screen.findByRole('region', { name: text.deepenHeading })).toBeVisible()
  })

  it('is not available when a source answers 422', async () => {
    flagsOn()
    serve([ranking()], [422])
    renderApp({ route: PAGE, session: owner })

    expect(await screen.findByText(strings.materials.notFound.title)).toBeVisible()
  })

  it.each([
    [
      'an error',
      [503],
      [sameMaterial()],
      () => screen.findByRole('button', { name: 'Reintentar' }),
    ],
    [
      'reads that differ',
      [ranking()],
      [signals({ topics_defined: 9 })],
      () => screen.findByText(text.changed),
    ],
    [
      'nothing to suggest',
      [ranking({ topics: [] })],
      [signals({ topics: [] })],
      () => screen.findByText(text.noReinforce),
    ],
    [
      'no topic defined',
      [ranking({ topics_defined: 0, topics: [] })],
      [signals({ topics_defined: 0, topics: [] })],
      () => screen.findByText(material.noTopics),
    ],
    [
      'no whole week',
      [ranking({ window: noWeek, topics: [] })],
      [signals({ window: noWeek, topics: [] })],
      () => screen.findByText(strings.activity.noWeeks),
    ],
    [
      'a subject that is not available',
      [404],
      [signals()],
      () => screen.findByText(strings.materials.notFound.title),
    ],
  ] as const)('has no accessibility violation with %s', async (_, topics, difficulty, ready) => {
    flagsOn()
    serve([...topics], [...difficulty])
    const { container } = renderApp({ route: PAGE, session: owner })
    await ready()

    await expectNoViolations(container)
  })
})

/** The approved copy. A change of any word has to be made here too, on purpose. */
const COPY = {
  link: 'Ver sugerencias para la clase',
  title: 'Sugerencias para la clase',
  loading: 'Cargando sugerencias…',
  experimental: 'Función experimental. Estas sugerencias no fueron validadas por docentes.',
  decision: 'Son ideas opcionales. Vos decidís si corresponde hacer algo.',
  deepenHeading: 'Para profundizar (temas más consultados)',
  interest: 'Que se consulte mucho muestra interés, no dificultad.',
  deepenText: 'Podrías profundizar este tema.',
  deepenEvidence: '7 respuestas citaron material de este tema.',
  practiceInterest:
    'Idea de práctica, por interés: proponer una actividad de aplicación sobre las páginas 7 a 9.',
  reinforceHeading: 'Para reforzar (posible dificultad, a verificar)',
  counted:
    'Se cuenta con una lista fija de expresiones: puede omitir estudiantes y también incluir a quienes quisieron decir otra cosa o ya resolvieron su duda. No es evidencia de que no hayan entendido.',
  reinforceText: 'Conviene verificar este tema con la clase y, si hace falta, reforzarlo.',
  reinforceEvidence:
    'De 7 estudiantes que preguntaron sobre este tema, 9 usaron al menos una vez una frase de no entender, de no poder resolver algo o de pedir otra explicación.',
  practiceDifficulty:
    'Idea de práctica, por posible dificultad: proponer un ejercicio breve sobre las páginas 7 a 9 y revisarlo en clase.',
  noReinforce:
    'No hay datos suficientes para sugerir temas para reforzar. Esto no significa que no haya temas para repasar.',
  absence:
    'Que un tema no aparezca en una lista no significa que se haya entendido. Para profundizar se muestran como máximo cinco temas. Para reforzar se necesitan al menos 7 estudiantes que hayan usado esas frases y 7 que no: puede no mostrarse un tema con pocos estudiantes o en el que casi todos las hayan usado.',
  changed: 'Los datos cambiaron entre las dos consultas. Volvé a intentar.',
  limits:
    'Las listas son incompletas: solo hay temas de documentos con temas, el ranking muestra hasta cinco y los grupos chicos no se muestran. Solo se cuentan semanas completas y estudiantes inscriptos. Las cifras pueden deberse a una evaluación cercana, a material que falta, a una respuesta que no ayudó o a la forma de preguntar.',
  anonymity:
    'Las cifras son agregadas, pero no son anónimas. Al combinarlas, al comparar consultas de distintas semanas o con cuentas de estudiante creadas a propósito podría deducirse información sobre una persona, sobre todo en grupos pequeños.',
}

describe('the wording of the recommendations', () => {
  it('is exactly the approved copy', () => {
    const written = Object.fromEntries(
      Object.entries(text).map(([key, value]) => [
        key,
        typeof value === 'function' ? (value as (a: number, b: number) => string)(7, 9) : value,
      ]),
    )

    expect(written).toEqual(COPY)
  })

  it('never calls a topic difficult, not understood, learned or ranked by priority', () => {
    const all = Object.values(text)
      .map((value) =>
        typeof value === 'function' ? (value as (a: number, b: number) => string)(5, 9) : value,
      )
      .join(' ')

    expect(all).not.toMatch(
      /difícil|no entendieron|no entendió|aprendieron|prioridad|puntaje|urgente|debés/i,
    )
  })
})
