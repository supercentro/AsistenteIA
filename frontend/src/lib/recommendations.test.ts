import { describe, expect, it } from 'vitest'
import { signal, signals } from '../tests/signals'
import { ranked, ranking } from '../tests/topics'
import { composeRecommendations } from './recommendations'

const id = (n: number) => `00000000-0000-4000-8000-00000000000${n}`

function compose(
  rankedTopics = [ranked()],
  signalTopics = [signal()],
  extra: Parameters<typeof signals>[0] = {},
) {
  const result = composeRecommendations(
    ranking({ topics: rankedTopics }),
    signals({ topics: signalTopics, ...extra }),
  )
  if (result === null) throw new Error('expected recommendations')
  return result
}

describe('composeRecommendations', () => {
  it('suggests deepening each ranked topic and reinforcing each listed one, with its basis', () => {
    const result = compose()

    expect(result.deepen).toEqual([{ basis: 'frequency', topic: ranked() }])
    expect(result.reinforce).toEqual([{ basis: 'difficulty', topic: signal() }])
  })

  it('composes each section from its own response only', () => {
    const alone = compose([ranked()], [])
    const both = compose([ranked()], [signal({ students_with_signal: 12 })])

    expect(both.deepen).toEqual(alone.deepen)
    expect(compose([], [signal()]).reinforce).toEqual(compose([ranked()], [signal()]).reinforce)
  })

  it('says nothing about a topic from its absence', () => {
    expect(compose([], []).deepen).toEqual([])
    expect(compose([ranked()], []).reinforce).toEqual([])
    expect(compose([], [signal()]).deepen).toEqual([])
  })

  it('orders by file name, first page, title and id, never by a figure', () => {
    const rows = [
      { topic_id: id(1), filename: 'b.pdf', start_page: 1, title: 'A', answers: 99 },
      { topic_id: id(2), filename: 'A.pdf', start_page: 10, title: 'A', answers: 90 },
      { topic_id: id(5), filename: 'a.pdf', start_page: 2, title: 'Z', answers: 80 },
      { topic_id: id(4), filename: 'a.pdf', start_page: 2, title: 'B', answers: 5 },
      { topic_id: id(3), filename: 'a.pdf', start_page: 2, title: 'B', answers: 6 },
    ]
    const expected = [id(3), id(4), id(5), id(2), id(1)]

    const result = compose(
      rows.map((row) => ranked(row)),
      rows.map((row) => signal({ ...row, students_with_signal: row.answers })),
    )

    expect(result.deepen.map((item) => item.topic.topic_id)).toEqual(expected)
    expect(result.reinforce.map((item) => item.topic.topic_id)).toEqual(expected)
  })

  it('passes an empty or hostile title through untouched', () => {
    const hostile = '<img src=x onerror=alert(1)>'
    const topics = [
      ranked({ topic_id: id(2), title: hostile }),
      ranked({ topic_id: id(1), title: '' }),
    ]

    const result = compose(topics, [])

    expect(result.deepen.map((item) => item.topic.title)).toEqual(['', hostile])
  })

  it('does not change the arrays it was given', () => {
    const topics = [ranked({ filename: 'z.pdf' }), ranked({ topic_id: id(2), filename: 'a.pdf' })]

    compose(topics, [])

    expect(topics[0]!.filename).toBe('z.pdf')
  })

  it.each([
    ['start', { start: '2026-01-12' }],
    ['end', { end: '2026-03-22' }],
    ['weeks', { weeks: 11 }],
  ])('gives nothing when the two windows differ in %s', (_, change) => {
    const base = ranking()
    // no topic in the signals, so that the window is the only thing that can differ
    const same = signals({ topics: [] })

    expect(composeRecommendations(base, same)).not.toBeNull()
    expect(
      composeRecommendations(base, { ...same, window: { ...base.window, ...change } }),
    ).toBeNull()
  })

  it.each([
    [
      'documents without topics',
      { documents_without_topics: [{ document_id: 'd', filename: 'a.md', reason: 'no_pages' }] },
    ],
    [
      'restarted documents',
      {
        restarted_documents: [{ document_id: 'd', filename: 'a.pdf', counting_from: '2026-02-02' }],
      },
    ],
  ] as const)('gives nothing when only one read lists %s', (_, change) => {
    const other = change as unknown as Parameters<typeof signals>[0]

    expect(composeRecommendations(ranking(), signals({ ...other, topics: [] }))).toBeNull()
    expect(
      composeRecommendations(
        ranking(other as Parameters<typeof ranking>[0]),
        signals({ topics: [] }),
      ),
    ).toBeNull()
  })

  it('accepts the same left-out documents listed in another order', () => {
    const rows = [
      { document_id: 'd1', filename: 'a.pdf', counting_from: '2026-02-02' },
      { document_id: 'd2', filename: 'b.pdf', counting_from: '2026-02-09' },
    ]

    expect(
      composeRecommendations(
        ranking({ restarted_documents: rows }),
        signals({ restarted_documents: [...rows].reverse(), topics: [] }),
      ),
    ).not.toBeNull()
  })

  it.each([
    ['title', { title: 'Otro nombre' }],
    ['document', { document_id: id(9) }],
    ['file name', { filename: 'otro.pdf' }],
    ['first page', { start_page: 2 }],
    ['last page', { end_page: 9 }],
    ['counted since', { counted_since: '2026-02-02' }],
  ])('gives nothing when a topic of both reads differs in %s', (_, change) => {
    expect(composeRecommendations(ranking(), signals({ topics: [signal(change)] }))).toBeNull()
  })

  it('gives nothing when the number of defined topics differs', () => {
    expect(composeRecommendations(ranking(), signals({ topics_defined: 4, topics: [] }))).toBeNull()
  })
})
