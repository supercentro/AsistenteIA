import type { StudentPracticeQuestion } from '../types/api'

/**
 * Review suggestions of one visit of practice (change `student-practice-questions`). Fixed rules
 * over the answers in memory: no model, no request, nothing kept. The thresholds are a choice
 * without pedagogical validation, so below them the screen says that there is too little to tell.
 */
export const ENOUGH_ANSWERS = 3

export interface PracticeTopic {
  title: string
  start_page: number
  end_page: number
  answered: number
  wrong: number
  /** At least three answered questions of the topic and at least half of them wrong. */
  reinforce: boolean
}

export type PracticeSource = StudentPracticeQuestion['sources'][number]

export interface PracticeSummary {
  answered: number
  right: number
  wrong: number
  /** Whole percentage of right answers; null before the first answer. */
  percent: number | null
  topics: PracticeTopic[]
  review: PracticeSource[]
}

export function summarizePractice(
  questions: readonly StudentPracticeQuestion[],
  answers: ReadonlyMap<string, number>,
): PracticeSummary {
  const topics = new Map<string, PracticeTopic>()
  const review = new Map<string, PracticeSource>()
  let answered = 0
  let right = 0
  for (const question of questions) {
    const chosen = answers.get(question.id)
    if (chosen === undefined) continue
    answered += 1
    const failed = chosen !== question.correct_option
    if (!failed) right += 1
    if (question.topic) {
      const { title, start_page, end_page } = question.topic
      const key = JSON.stringify([title, start_page, end_page])
      const topic = topics.get(key) ?? {
        title,
        start_page,
        end_page,
        answered: 0,
        wrong: 0,
        reinforce: false,
      }
      topic.answered += 1
      if (failed) topic.wrong += 1
      topics.set(key, topic)
    }
    if (failed) {
      for (const source of question.sources) {
        review.set(JSON.stringify([source.page_number, source.snippet]), source)
      }
    }
  }
  const page = (source: PracticeSource) => source.page_number ?? Number.MAX_SAFE_INTEGER
  return {
    answered,
    right,
    wrong: answered - right,
    percent: answered === 0 ? null : Math.round((right * 100) / answered),
    topics: [...topics.values()]
      .filter((topic) => topic.wrong > 0)
      .map((topic) => ({
        ...topic,
        reinforce: topic.answered >= ENOUGH_ANSWERS && topic.wrong * 2 >= topic.answered,
      }))
      .sort((a, b) => Number(b.reinforce) - Number(a.reinforce) || a.start_page - b.start_page),
    review: [...review.values()].sort((a, b) => page(a) - page(b)),
  }
}
