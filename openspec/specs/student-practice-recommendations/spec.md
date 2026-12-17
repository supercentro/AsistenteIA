# student-practice-recommendations Specification

## Purpose

A student reads, for one enrolled subject, a short list of what to practise next, each item explained by a fixed rule and the figures behind it, derived on reading from their own saved practice and visible to nobody else.

## Requirements

### Requirement: Recommendations are off unless all five switches are on
The system SHALL answer the recommendation route only when the four practice and progress switches and `ADAPTIVE_RECOMMENDATIONS_ENABLED` are all on, checking in the order `401`, `403` role, `404` switches, `404` enrolment. Every switch SHALL be off by default.

#### Scenario: Interface switches
- **WHEN** any of the five interface switches is off
- **THEN** the panel is not shown and no request for recommendations is made

#### Scenario: Default configuration
- **WHEN** the application starts with the default settings
- **THEN** the route answers `404` and the panel is not shown

#### Scenario: One of the four earlier switches is off
- **WHEN** the fifth switch is on and any of the other four is off
- **THEN** the route answers `404`

#### Scenario: The fifth switch is turned off
- **WHEN** only `ADAPTIVE_RECOMMENDATIONS_ENABLED` is off
- **THEN** the recommendation route answers `404` and the history, the figures, the evolution and the overview keep working

### Requirement: A student reads only their own recommendations
The system SHALL take the student from the session, SHALL require enrolment in the subject and SHALL NOT take a student, role or limit from the request. An unknown or foreign subject SHALL give the same `404`, and a malformed identifier a `404` with the same error code. Reading SHALL NOT require consent for the privacy policy version in force at the time the answers were saved.

#### Scenario: Another student
- **WHEN** a student reads a subject where only another student has saved practice
- **THEN** the list is empty and nothing of the other student appears

#### Scenario: Not enrolled
- **WHEN** a student who is not enrolled, or was removed, asks for the subject
- **THEN** the response is `404`

#### Scenario: Wrong role
- **WHEN** a teacher or an administrator calls the route
- **THEN** the response is `403`, and without a session `401`

#### Scenario: Malformed identifier
- **WHEN** the subject identifier is not a valid identifier
- **THEN** the response is the same status and error code as for an unknown one

### Requirement: Nothing is recommended without saved practice
The system SHALL return an empty list, with the number of saved attempts, when the student has no saved attempt in the subject, and the interface SHALL say that a saved practice is needed. It SHALL NOT recommend from the question bank alone.

#### Scenario: No saved practice
- **WHEN** an enrolled student with published questions in the subject and no saved attempt reads the route
- **THEN** the list is empty, the number of attempts is `0` and no document is suggested

### Requirement: A topic to reinforce
The system SHALL recommend `reinforce` for a topic (document and title) with at least 3 distinct answered questions of which half or more are wrong in their latest stored answer, with the thresholds of `practice-assessment`. Only answers to questions published when the list is read SHALL count, for `reinforce` and `look`; no stored answer SHALL be changed or deleted.

#### Scenario: Enough answers, mostly wrong
- **WHEN** 2 of 3 questions of a topic are wrong in their latest answer
- **THEN** the topic is recommended as `reinforce` with its answered and correct counts

#### Scenario: A question corrected later
- **WHEN** a question was wrong and its latest answer is right
- **THEN** it counts as right

#### Scenario: Figures can differ from the history
- **WHEN** some stored answers belong to questions that are no longer published
- **THEN** the history and its cumulative figures still count them and the recommendation does not

#### Scenario: A withdrawn topic beside a published one
- **WHEN** every question of a topic answered wrong is deleted or returned to draft and its document still has other published questions
- **THEN** the topic is not recommended, the stored answers remain and the history keeps showing them

#### Scenario: A topic withdrawn in part
- **WHEN** some questions of a topic are no longer published
- **THEN** only the answers to the published ones are counted, in the figures and against the minimum of 3

#### Scenario: A question published again
- **WHEN** a question returned to draft is published again and the student has not answered it since
- **THEN** its latest stored answer counts again

### Requirement: A topic to look at
The system SHALL recommend `look` for a topic with at least one wrong latest answer to a published question that does not reach the bar of `reinforce`, and SHALL mark the item `few` when fewer than 3 published questions of the topic were answered.

#### Scenario: Small sample
- **WHEN** the only answered question of a topic is wrong
- **THEN** the topic is recommended as `look` and marked `few`

#### Scenario: Mostly right
- **WHEN** 1 of 3 answered questions of a topic is wrong
- **THEN** the topic is recommended as `look` and not marked `few`

#### Scenario: Nothing wrong
- **WHEN** every latest answer to a published question of a topic is right
- **THEN** the topic is not recommended by this rule

### Requirement: A document with questions left
The system SHALL recommend `continue` for a document of the subject where the student has at least one saved attempt and fewer published questions answered at their current revision than published questions, and `start` for a document with at least one published question and no saved answer of the student, only when the student has at least one saved attempt in the subject. A question edited after it was answered SHALL count as not answered.

#### Scenario: Questions left
- **WHEN** a document has 10 published questions and the student answered 4 at their current revision
- **THEN** it is recommended as `continue` with 4 answered of 10 published

#### Scenario: A question was edited
- **WHEN** the teacher edits an answered question
- **THEN** that question no longer counts as answered for `continue`

#### Scenario: Untouched document
- **WHEN** a document has published questions and the student has no saved attempt of that document, and has saved practice of another document
- **THEN** it is recommended as `start`

#### Scenario: Everything answered
- **WHEN** every published question of a document is answered at its current revision
- **THEN** the document is not recommended by these rules

#### Scenario: No published questions
- **WHEN** a document has no published question
- **THEN** it is never recommended

### Requirement: Fixed order and bounded size
The system SHALL order the items by kind (`reinforce`, `look`, `continue`, `start`), then by the lower share of right answers for the first two kinds and by the higher number of questions left for the last two, then by file name, title and identifier so that the order is the same on every read, SHALL show at most 5 items and SHALL return the total number of items found.

#### Scenario: Same data, same list
- **WHEN** the route is read twice with no change in between
- **THEN** both responses are identical

#### Scenario: More than the limit
- **WHEN** 8 items qualify
- **THEN** 5 are returned in order and the total is `8`

### Requirement: Each recommendation says why
Each item SHALL carry its kind, the document and topic title, and the counts it was derived from, and no free text, level, score, rank or prediction. The interface SHALL state the rule and the figures in words, speaking of this practice and never of the student's ability, and SHALL say that the list is a suggestion by fixed rules that can be wrong.

#### Scenario: Response fields
- **WHEN** the response is read
- **THEN** it has only identifiers, file names, topic titles, kinds, counts, the attempts count and the total, and no field naming a level, rank, grade or advice text

#### Scenario: Wording
- **WHEN** an item is shown
- **THEN** the text names the rule and the figures and does not label the student

#### Scenario: Only published questions
- **WHEN** a `reinforce` or `look` item is shown
- **THEN** its rule says that only published questions count

#### Scenario: Doubtful questions
- **WHEN** the panel is shown
- **THEN** its notice names the doubtful quality of the questions as one cause of a wrong suggestion

### Requirement: Derived only, stored nowhere
The system SHALL compute the list on reading from the saved attempts, their answers and the published questions, SHALL NOT create, change or delete any row, SHALL NOT call a model or send anything to a provider, and SHALL NOT write a figure, an answer, a question text or a question identifier to a log.

#### Scenario: No change of state
- **WHEN** the route is read many times
- **THEN** no table has a different row count or content and no provider call is made

#### Scenario: Deleting history
- **WHEN** the student deletes their saved attempts of a subject
- **THEN** the next reading reflects it and the list is empty

#### Scenario: Logs
- **WHEN** the route is called
- **THEN** no log line carries a figure, an answer, a title or a question identifier

### Requirement: Bounded work
The system SHALL read a constant number of statements regardless of the number of attempts, documents or topics, scoped by the student and the subject in the query, and SHALL answer in less time than the limit measured for the worst case before the change is closed.

#### Scenario: Worst case
- **WHEN** a student has the maximum stored attempts of the subject, with many documents and topics
- **THEN** the response arrives within the recorded limit and no request produces a `500`

### Requirement: The privacy policy names this use
The policy version in force SHALL name that the saved practice is also used to suggest what to practise next, derived on reading, seen only by the student and with no model, and the version SHALL change so that every student accepts it again before an action that needs consent. Reading saved results SHALL stay possible without it.

#### Scenario: Re-acceptance
- **WHEN** a student who accepted `2026-12-v2` signs in
- **THEN** they are asked to accept `2026-12-v3` before chatting or saving a practice

### Requirement: Accessible and honest presentation
The panel SHALL be usable by keyboard and screen reader, SHALL work at a width of 320 px without horizontal scrolling and with no accessibility violation, SHALL not rely on colour alone, SHALL announce loading, empty and error states, and SHALL link each item to the existing practice page of its document.

#### Scenario: Keyboard and small screen
- **WHEN** the panel is used by keyboard at 320 px
- **THEN** every link is reachable, the focus is visible and nothing needs horizontal scrolling

#### Scenario: Error
- **WHEN** the route fails
- **THEN** the panel shows an error state and the rest of the page keeps working
