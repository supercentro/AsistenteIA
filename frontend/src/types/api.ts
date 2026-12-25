import type { components, paths } from './api.generated'

/** Payload types come from docs/api-spec.yml through the generated file; never redeclare them. */
export type User = components['schemas']['User']
export type UserRole = NonNullable<User['role']>
export type Subject = components['schemas']['Subject']
export type SubjectCreate = components['schemas']['SubjectCreate']
export type Document = components['schemas']['Document']
export type Enrollment = components['schemas']['Enrollment']
// The contract does not mark the fields of these four schemas as required, but the API always sends
// them (spec `rag-chat` and `conversation-history`): `Required` states what the backend guarantees.
export type Source = Required<components['schemas']['Source']>
export type Conversation = Required<components['schemas']['Conversation']>
/** Whether the sources of an answer were cited by it or only retrieved (null: no sources). */
export type SourceAttribution = NonNullable<components['schemas']['Message']['attribution']>
export type Message = Omit<
  Required<components['schemas']['Message']>,
  'sources' | 'attribution'
> & {
  sources: Source[]
  /** Absent when the server does not send it: the sources are then shown as retrieved. */
  attribution?: SourceAttribution | null
}
export type ChatResponse = Omit<components['schemas']['ChatResponse'], 'sources'> & {
  sources: Source[]
}
export type DocumentStatus = Document['status']
export type ActivityResponse = components['schemas']['ActivityResponse']
export type TopicRankingResponse = components['schemas']['TopicRankingResponse']
export type LearningSignalsResponse = components['schemas']['LearningSignalsResponse']
export type DocumentTopicsResponse = components['schemas']['DocumentTopicsResponse']
export type DocumentTopicsUpdate = components['schemas']['DocumentTopicsUpdate']
export type PreferencesResponse = components['schemas']['PreferencesResponse']
export type PreferencesUpdate = components['schemas']['PreferencesUpdate']
export type TokenResponse = components['schemas']['TokenResponse']
export type MfaChallengeResponse = components['schemas']['MfaChallengeResponse']
export type MfaVerifyRequest =
  paths['/auth/mfa/verify']['post']['requestBody']['content']['application/json']
/** What the login answers: the token, or for an administrator a challenge to complete. */
export type LoginResponse = TokenResponse | MfaChallengeResponse
export type RegisterRequest = components['schemas']['RegisterRequest']
export type ApiErrorBody = components['schemas']['Error']
export type LoginRequest =
  paths['/auth/login']['post']['requestBody']['content']['application/json']
export type LlmUsageResponse = components['schemas']['LlmUsageResponse']
export type UsageTotals = components['schemas']['UsageTotals']
export type UsageDay = components['schemas']['UsageDay']
export type UsageModelDay = components['schemas']['UsageModelDay']
export type UsageBudget = components['schemas']['UsageBudget']
export type PracticeQuestion = components['schemas']['PracticeQuestionView']
export type PracticeQuestionList = components['schemas']['PracticeQuestionList']
export type PracticeQuestionEdit = components['schemas']['PracticeQuestionEdit']
export type PracticeGenerationRequest = components['schemas']['PracticeGenerationRequest']
export type PracticeGenerationResponse = components['schemas']['PracticeGenerationResponse']
export type StudentPracticeDocumentList = components['schemas']['StudentPracticeDocumentList']
export type StudentPracticeQuestionList = components['schemas']['StudentPracticeQuestionList']
export type StudentPracticeQuestion = components['schemas']['StudentPracticeQuestion']
export type AttemptSubmission = components['schemas']['AttemptSubmission']
export type AttemptSaved = components['schemas']['AttemptSaved']
export type AttemptSummary = components['schemas']['AttemptSummary']
export type AttemptList = components['schemas']['AttemptList']
export type AttemptDetail = components['schemas']['AttemptDetail']
export type ProgressResponse = components['schemas']['ProgressResponse']
export type EvolutionPoint = components['schemas']['EvolutionPoint']
export type EvolutionResponse = components['schemas']['EvolutionResponse']
export type OverviewItem = components['schemas']['OverviewItem']
export type OverviewResponse = components['schemas']['OverviewResponse']
export type RecommendationItem = components['schemas']['RecommendationItem']
export type RecommendationsResponse = components['schemas']['RecommendationsResponse']
export type QualityRun = components['schemas']['RunSummary']
export type QualityRunList = components['schemas']['RunList']
export type QualityRunDetail = components['schemas']['RunDetail']
export type QualityCase = components['schemas']['CaseResult']
export type QualityComparison = components['schemas']['RunComparison']
