# Spec Delta

## MODIFIED Requirements

### Requirement: List conversations for the authenticated student

`GET /conversations` SHALL return the conversations of the authenticated student, ordered by creation time descending. An optional `subject_id` query parameter SHALL filter by subject. `last_message_preview` SHALL hold the start of the conversation's first question as one line of plain text of at most 80 characters. Only students SHALL access this endpoint; teachers SHALL receive 403.

#### Scenario: Student lists all conversations
- **WHEN** a student with conversations calls `GET /conversations`
- **THEN** the response is an array of conversations with `id`, `subject_id`, `created_at`, and `last_message_preview`, ordered by `created_at` descending

#### Scenario: Student filters by subject
- **WHEN** a student calls `GET /conversations?subject_id=<uuid>`
- **THEN** only conversations of that subject are returned

#### Scenario: Student with no conversations
- **WHEN** a student with no conversations calls `GET /conversations`
- **THEN** the response is an empty array

#### Scenario: Teacher attempts to list
- **WHEN** a teacher calls `GET /conversations`
- **THEN** the endpoint returns 403

#### Scenario: Student sees only own conversations
- **WHEN** two students each have conversations
- **THEN** each student sees only their own conversations

#### Scenario: Preview of the first question
- **WHEN** a conversation has two or more questions
- **THEN** its preview is the start of the first one and does not change when another is asked

#### Scenario: Long or multi-line question
- **WHEN** the first question has line breaks, control characters or more than 80 characters
- **THEN** the preview is one line without control characters, at most 80 characters, ending in an ellipsis when cut

#### Scenario: No question to preview
- **WHEN** a conversation has no question with visible text
- **THEN** its preview is null

#### Scenario: A preview never crosses students
- **WHEN** two students have conversations in the same subject
- **THEN** each list carries previews only of the caller's own conversations, and a teacher is still refused
