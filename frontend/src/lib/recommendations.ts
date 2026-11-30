import type { LearningSignalsResponse, TopicRankingResponse } from '../types/api'

/*
 * Suggestions for the teacher (change `teacher-pedagogical-recommendations`).
 *
 * A fixed function of two aggregate reads: one suggestion per row of each, with no threshold,
 * ratio or score of its own. Each section is made from one response only, so the two kinds of
 * evidence are never combined, and nothing is derived from a topic being absent.
 */

type RankedTopic = TopicRankingResponse['topics'][number]
type SignalTopic = LearningSignalsResponse['topics'][number]

export interface FrequencySuggestion {
  basis: 'frequency'
  topic: RankedTopic
}

export interface DifficultySuggestion {
  basis: 'difficulty'
  topic: SignalTopic
}

export interface Recommendations {
  deepen: FrequencySuggestion[]
  reinforce: DifficultySuggestion[]
}

interface Placed {
  filename: string
  start_page: number
  title: string
  topic_id: string
}

const compare = (a: string | number, b: string | number) => (a < b ? -1 : a > b ? 1 : 0)

/** By document and page, never by a figure: the order says nothing about priority. */
function byPlace(a: Placed, b: Placed): number {
  return (
    compare(a.filename.toLowerCase(), b.filename.toLowerCase()) ||
    compare(a.start_page, b.start_page) ||
    compare(a.title, b.title) ||
    compare(a.topic_id, b.topic_id)
  )
}

/** The same rows, in any order, compared on the values that describe the material. */
function sameRows<T>(a: T[], b: T[], values: (row: T) => (string | number)[]): boolean {
  const written = (rows: T[]) => JSON.stringify(rows.map((r) => JSON.stringify(values(r))).sort())
  return written(a) === written(b)
}

const placeOf = (t: RankedTopic | SignalTopic) => [
  t.document_id,
  t.title,
  t.filename,
  t.start_page,
  t.end_page,
  t.counted_since,
]

/**
 * Whether the two reads describe the same weeks and material. A week can end, a student be removed,
 * or a topic or file change between them. A change that shows in none of these values is not seen:
 * the contract has no version of the material.
 */
function describeTheSame(ranking: TopicRankingResponse, signals: LearningSignalsResponse): boolean {
  const ranked = new Map(ranking.topics.map((t) => [t.topic_id, t]))
  return (
    ranking.window.start === signals.window.start &&
    ranking.window.end === signals.window.end &&
    ranking.window.weeks === signals.window.weeks &&
    ranking.topics_defined === signals.topics_defined &&
    sameRows(ranking.documents_without_topics, signals.documents_without_topics, (d) => [
      d.document_id,
      d.filename,
      d.reason,
    ]) &&
    sameRows(ranking.restarted_documents, signals.restarted_documents, (d) => [
      d.document_id,
      d.filename,
      d.counting_from,
    ]) &&
    signals.topics.every((topic) => {
      const other = ranked.get(topic.topic_id)
      return !other || sameRows([other], [topic], placeOf)
    })
  )
}

/** `null` when the two reads do not describe the same thing: then nothing is suggested. */
export function composeRecommendations(
  ranking: TopicRankingResponse,
  signals: LearningSignalsResponse,
): Recommendations | null {
  if (!describeTheSame(ranking, signals)) return null
  return {
    deepen: [...ranking.topics].sort(byPlace).map((topic) => ({ basis: 'frequency', topic })),
    reinforce: [...signals.topics].sort(byPlace).map((topic) => ({ basis: 'difficulty', topic })),
  }
}
