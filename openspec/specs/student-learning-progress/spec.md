# student-learning-progress Specification

## Purpose

Lets a student see, for their own saved practice, how their results change over time, how much of a document's questions they have covered and where they stand across their subjects, with nothing stored and nothing shown to anyone else.

## Requirements

### Requirement: Progress views are off unless all four switches are on
The system SHALL answer `404` on the progress routes unless practice questions, student practice, practice history and learning progress are all on; all are off by default. Authentication and the role check SHALL come first.

#### Scenario: Off by default
- **WHEN** an enrolled student reads the evolution or the overview with the learning-progress switch off
- **THEN** the response is `404`

#### Scenario: A practice switch off
- **WHEN** the learning-progress switch is on and any of the three practice switches is off
- **THEN** the response is `404`

#### Scenario: Other roles
- **WHEN** a teacher, an administrator or an anonymous caller reads these routes
- **THEN** the response is `403`, `403` or `401`

### Requirement: A student reads only their own progress
Every figure SHALL be computed from the caller's own attempts and nobody else's. Reading SHALL require enrolment, not consent. An unknown, foreign or malformed identifier SHALL give the same `404`.

#### Scenario: Another student in the same subject
- **WHEN** two students practised the same document and one reads their evolution
- **THEN** the figures contain only that student's attempts

#### Scenario: Not enrolled
- **WHEN** a student who is not enrolled, or was removed, reads the evolution of a subject
- **THEN** the response is `404`; after enrolment again the figures are back

#### Scenario: Foreign or malformed identifier
- **WHEN** the document belongs to another subject, does not exist or is not a valid identifier
- **THEN** the response is the same `404`

#### Scenario: After withdrawing consent
- **WHEN** an enrolled student who withdrew consent reads their progress
- **THEN** it works

### Requirement: Evolution of a document
The system SHALL return, for one document of a subject, the student's saved attempts in time order, each with its own result (session) and the cumulative result after it. The cumulative result after an attempt counts each distinct question once, with its latest answer among that attempt and the earlier ones, as a whole percentage.

#### Scenario: A question repeated and corrected
- **WHEN** a question was wrong in the first attempt and right in the second
- **THEN** the cumulative result after the first counts it wrong and after the second counts it right, once

#### Scenario: Session and cumulative apart
- **WHEN** a student opens the evolution
- **THEN** each point carries its session result and its cumulative result as separate, labelled fields

#### Scenario: No attempts
- **WHEN** the student saved nothing for that document
- **THEN** the series is empty and the screen says so, with no percentage

#### Scenario: Question changed or deleted afterwards
- **WHEN** the teacher edits, unpublishes or deletes a question that appears in stored attempts
- **THEN** the series is the same as before

### Requirement: The series is bounded
The system SHALL return at most one point per stored attempt and SHALL NOT return more than the 50 attempts per student and document that `practice-assessment` keeps, and the number of statements SHALL NOT grow with the number of attempts.

#### Scenario: Limit reached
- **WHEN** a student has the maximum number of attempts for a document
- **THEN** the response contains all of them and the number of queries is the same as for one attempt

#### Scenario: Oldest attempt removed
- **WHEN** the limit of `practice-assessment` removed the oldest attempt
- **THEN** the series starts at the oldest remaining one and the screen says it covers the attempts still stored

### Requirement: A neutral statement of change
The system SHALL give the difference in percentage points between the first and the latest cumulative result only when the series has at least 3 attempts, and otherwise SHALL say there are too few to state a change. The wording SHALL describe figures, never the ability, effort or level of the person.

#### Scenario: Three attempts
- **WHEN** the first cumulative result is 40 % and the latest is 70 %
- **THEN** the change is shown as +30 points with the explanation of what is compared

#### Scenario: Two attempts
- **WHEN** the series has 2 attempts
- **THEN** no difference is shown, only the notice of too few attempts

#### Scenario: A fall
- **WHEN** the latest cumulative result is lower than the first
- **THEN** the change is shown as a negative number of points, with no wording about failure

### Requirement: Coverage of a document
The system SHALL report, for one document, how many of its currently published questions the student has answered at their current revision, and how many are published. A question edited after the student answered it SHALL NOT count as covered.

#### Scenario: Partly covered
- **WHEN** a document has 10 published questions and the student answered 4 at their current revision
- **THEN** the response says 4 of 10

#### Scenario: A question edited
- **WHEN** the teacher edits a question the student had answered
- **THEN** it stops counting as covered and the total of published questions is unchanged

#### Scenario: Unpublished or deleted question
- **WHEN** a question the student answered is unpublished or deleted
- **THEN** it is in neither number

#### Scenario: No published questions
- **WHEN** the document has no published question
- **THEN** the coverage is 0 of 0 and no percentage is shown

### Requirement: Overview of the student's subjects
The system SHALL list the subjects the student is enrolled in and where they have saved practice, with the number of attempts, the date of the latest one and the cumulative figure of the subject, most recently practised first, paginated.

#### Scenario: Several subjects
- **WHEN** a student practised in two of three enrolled subjects
- **THEN** the two appear, the one practised last first, and the third does not

#### Scenario: Unenrolled subject
- **WHEN** the student was removed from a subject where they had attempts
- **THEN** that subject is not listed

#### Scenario: Nothing saved
- **WHEN** the student has saved no practice in any subject
- **THEN** the screen says so and shows no percentage

#### Scenario: Figures agree with the history
- **WHEN** the overview and the cumulative figures of `practice-assessment` are read for the same subject
- **THEN** they give the same answered, correct and percentage

### Requirement: Derived only, stored nowhere
The system SHALL compute every figure of this capability on reading from the attempts that `practice-assessment` stores, SHALL NOT create or change any stored data, and SHALL NOT call a model.

#### Scenario: Reading changes nothing
- **WHEN** a student reads their evolution and overview any number of times
- **THEN** no row is created, changed or deleted

#### Scenario: Deleting attempts
- **WHEN** a student deletes an attempt, a subject's practice or all of it
- **THEN** the next reading no longer includes it and no copy of the figures survives

#### Scenario: Document, subject or account deleted
- **WHEN** a document, a subject or the account is deleted
- **THEN** the corresponding series, coverage and overview entries are gone

### Requirement: No evaluation, ranking or recommendation
The system SHALL NOT show another person's figures, rank or grade, label a level of mastery, set goals or streaks, send notifications, or suggest what to practise beyond the fixed review rules of `practice-assessment`. No teacher, administrator, aggregate or log SHALL read these figures.

#### Scenario: Responses carry no label of level
- **WHEN** any response of these routes is read
- **THEN** it has only counts, percentages, dates and the neutral difference, and no field naming a level, rank or recommendation

#### Scenario: Logs
- **WHEN** a progress route is called
- **THEN** no log line carries a figure, an answer or a question text

### Requirement: Accessible and honest presentation
The interface SHALL draw the evolution as a chart with an equivalent table, SHALL NOT rely on colour alone, SHALL work at 320 px width, SHALL say that the results are the student's own practice and may include questions of doubtful quality, and SHALL show an error, not stale figures, when a reading fails.

#### Scenario: Table alternative
- **WHEN** a student opens the evolution
- **THEN** the same points are available as a table reachable by keyboard and by a screen reader

#### Scenario: Small screen
- **WHEN** the page is viewed at 320 px
- **THEN** nothing is cut off and there is no horizontal scrolling of the page

#### Scenario: A failed refresh
- **WHEN** a reading fails after figures were shown
- **THEN** the screen shows the error and does not present the old figures as current

#### Scenario: Switch off in the browser
- **WHEN** the frontend switch for learning progress is off
- **THEN** no entry, route or request for these views exists
