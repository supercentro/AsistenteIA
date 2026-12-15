import { describe, expect, it } from 'vitest'
import type { StudentPracticeQuestion } from '../types/api'
import { summarizePractice } from './practiceSummary'

const JOINS = { title: 'Joins', start_page: 4, end_page: 6 }
const KEYS = { title: 'Claves', start_page: 1, end_page: 3 }

function question(
  id: string,
  overrides: Partial<StudentPracticeQuestion> = {},
): StudentPracticeQuestion {
  return {
    id,
    revision: 1,
    text: `Pregunta ${id}`,
    options: ['a', 'b', 'c', 'd'],
    correct_option: 0,
    explanation: 'Porque sí.',
    topic: null,
    sources: [{ page_number: 2, snippet: `fragmento ${id}` }],
    ...overrides,
  }
}

const answers = (entries: Record<string, number>) => new Map(Object.entries(entries))

describe('summarizePractice', () => {
  it('is empty before any answer', () => {
    expect(summarizePractice([question('1')], answers({}))).toEqual({
      answered: 0,
      right: 0,
      wrong: 0,
      percent: null,
      topics: [],
      review: [],
    })
  })

  it('counts only the answered questions and rounds the percentage', () => {
    const questions = ['1', '2', '3', '4'].map((id) => question(id))

    const summary = summarizePractice(questions, answers({ '1': 0, '2': 0, '3': 1 }))

    expect(summary).toMatchObject({ answered: 3, right: 2, wrong: 1, percent: 67 })
  })

  it.each([
    ['the only answer of the topic is wrong', [1], false],
    ['two of two are wrong', [1, 1], false],
    ['one of three is wrong', [1, 0, 0], false],
    ['two of three are wrong', [1, 1, 0], true],
    ['two of four are wrong', [1, 1, 0, 0], true],
  ])('marks a topic as worth reinforcing only with enough answers: %s', (_, chosen, expected) => {
    const questions = chosen.map((_, index) => question(String(index), { topic: JOINS }))

    const summary = summarizePractice(
      questions,
      new Map(chosen.map((option, index) => [String(index), option])),
    )

    expect(summary.topics).toEqual([
      {
        ...JOINS,
        answered: chosen.length,
        wrong: chosen.filter((option) => option !== 0).length,
        reinforce: expected,
      },
    ])
  })

  it('lists only topics with a wrong answer, those to reinforce first and then by page', () => {
    const questions = [
      question('k', { topic: KEYS }),
      question('j1', { topic: JOINS }),
      question('j2', { topic: JOINS }),
      question('j3', { topic: JOINS }),
      question('fine', { topic: { title: 'Vistas', start_page: 9, end_page: 9 } }),
    ]

    const summary = summarizePractice(questions, answers({ k: 1, j1: 1, j2: 1, j3: 0, fine: 0 }))

    expect(summary.topics.map((topic) => [topic.title, topic.reinforce])).toEqual([
      ['Joins', true],
      ['Claves', false],
    ])
  })

  it('lists the material of the wrong answers once each, in page order', () => {
    const shared = { page_number: 7, snippet: 'compartido' }
    const questions = [
      question('1', { sources: [shared, { page_number: null, snippet: 'sin página' }] }),
      question('2', { sources: [{ page_number: 2, snippet: 'antes' }, shared] }),
      question('3', { sources: [{ page_number: 1, snippet: 'acertada' }] }),
    ]

    const summary = summarizePractice(questions, answers({ '1': 3, '2': 3, '3': 0 }))

    expect(summary.review).toEqual([
      { page_number: 2, snippet: 'antes' },
      shared,
      { page_number: null, snippet: 'sin página' },
    ])
  })
})
