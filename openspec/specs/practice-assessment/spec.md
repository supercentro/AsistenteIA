# practice-assessment Specification

## Purpose
Lets a student keep, review, compare and delete the results of their own practice, without anyone else seeing them.

## Requirements

### Requirement: Saved practice is off unless all three switches are on
The system SHALL answer `404` on saving and reading routes unless practice questions, student practice and practice history are all on; all are off by default. The deleting routes SHALL keep working. Authentication and the role check SHALL come first.

#### Scenario: Off by default
- **WHEN** an enrolled student saves or reads history with the history switch off
- **THEN** the response is `404`

#### Scenario: Deleting while off
- **WHEN** a student deletes their saved practice with the switches off
- **THEN** it is deleted

#### Scenario: Other roles
- **WHEN** a teacher, an administrator or an anonymous caller calls any of these routes
- **THEN** the response is `403`, `403` or `401`

### Requirement: Saving is the student's explicit act
The system SHALL store a practice only when the student asks for it, and the interface SHALL say what is stored before the action.

#### Scenario: Practising without saving
- **WHEN** a student answers and leaves without saving
- **THEN** no request carries an answer and nothing is stored

#### Scenario: Without current consent
- **WHEN** a student without consent for the current policy version saves
- **THEN** the response is `403` with code `CONSENT_REQUIRED` and nothing is stored

### Requirement: The server grades
The system SHALL decide whether each answer is right from the stored question, and SHALL accept only question identifiers, revisions and chosen options. Saving SHALL require enrolment in the subject and a document of that subject.

#### Scenario: Graded by the server
- **WHEN** a student submits chosen options
- **THEN** the stored result follows the stored correct options

#### Scenario: A claimed result
- **WHEN** the body carries a result, a score or another unknown field
- **THEN** the response is `422` and nothing is stored

#### Scenario: Not enrolled or foreign
- **WHEN** the student is not enrolled, or the document or a question belongs elsewhere
- **THEN** the response is `404` for the subject or document, and a foreign question does not count

#### Scenario: Invalid submission
- **WHEN** the submission is empty, has more than 100 answers, repeats a question or an option is out of range
- **THEN** the response is `422` and nothing is stored

### Requirement: Changed questions do not count
An answer SHALL count only if its question is published at the submitted revision. The response SHALL say how many were skipped.

#### Scenario: One question edited meanwhile
- **WHEN** one of three answered questions was edited or unpublished before saving
- **THEN** two are stored and one is reported as skipped

#### Scenario: All changed
- **WHEN** no answer counts
- **THEN** the response is `409` and nothing is stored

### Requirement: Saving twice stores once
The system SHALL identify a submission by the student and its attempt key.

#### Scenario: Retry
- **WHEN** the same submission is sent twice, also at the same time
- **THEN** one attempt exists and both responses describe it

### Requirement: Only what is needed is stored
The system SHALL store per answer the question reference and revision, the chosen option, the result and the topic it had, and no question text, option, explanation or fragment.

#### Scenario: Stored fields
- **WHEN** an attempt is saved
- **THEN** its rows hold only the fields of the design

### Requirement: A stored result never changes
The system SHALL NOT modify or re-grade a stored attempt, whatever happens to its questions.

#### Scenario: The teacher edits or deletes a question
- **WHEN** a question of a stored attempt is edited, unpublished or deleted
- **THEN** the attempt's results and the figures are the same, and its text is no longer shown

### Requirement: A student reads only their own history
Every read and deletion SHALL be limited to the caller. Reading SHALL require enrolment, not consent. An unknown, foreign or malformed identifier SHALL give the same `404`.

#### Scenario: Another student's attempt
- **WHEN** a student reads or deletes an attempt of another student, in the same subject
- **THEN** the response is `404` and nothing changes

#### Scenario: Unenrolled
- **WHEN** a removed student reads history
- **THEN** the response is `404`; after enrolment again the attempts are back

#### Scenario: After withdrawing consent
- **WHEN** an enrolled student who withdrew consent reads or deletes
- **THEN** it works

#### Scenario: History detail
- **WHEN** a student opens an attempt
- **THEN** each answer shows result and topic, and question and option text only if the question is still published at that revision

### Requirement: Figures per subject and topic
The system SHALL show, per subject and per (document, topic title), the distinct questions answered and how many are right in their latest answer, as a whole percentage. These cumulative figures SHALL be computed over the stored attempts and SHALL be shown apart from the figures of one attempt.

#### Scenario: A repeated question
- **WHEN** a question was wrong and later right
- **THEN** it counts once, as right

#### Scenario: Session and cumulative
- **WHEN** a student opens the history
- **THEN** each attempt shows its own result and the accumulated figures are labelled as such

#### Scenario: Without topic
- **WHEN** answered questions have no topic
- **THEN** they appear grouped as without topic

#### Scenario: No history
- **WHEN** the student has saved nothing
- **THEN** the screen says so and shows no percentage

### Requirement: What to reinforce follows fixed rules
A topic SHALL be marked to reinforce only with at least 3 distinct questions and half or more wrong, and otherwise marked for a look when something is wrong. With fewer than 3 the screen SHALL say there are too few. No model is used.

#### Scenario: Small sample
- **WHEN** the only question of a topic is wrong
- **THEN** it is marked for a look with the notice of too few

### Requirement: Two sessions can be compared
The interface SHALL compare two attempts of the same document: the score of each and, among questions both answered at the same revision, which improved and which worsened.

#### Scenario: Nothing in common
- **WHEN** the two attempts share no question at the same revision
- **THEN** only the two scores are shown, with that explanation

### Requirement: The student deletes what was saved
The student SHALL be able to delete one attempt, those of a subject and all of them. Deleting a document or a subject SHALL delete its attempts.

#### Scenario: Delete all
- **WHEN** a student deletes all saved practice
- **THEN** none of theirs remains and others' is untouched

#### Scenario: Document deleted
- **WHEN** the teacher deletes a document
- **THEN** its attempts are gone

### Requirement: Saved practice is bounded
The system SHALL keep at most 50 attempts per student and document, removing the oldest in the same transaction and saying so, SHALL paginate the history and SHALL limit how often a student saves.

#### Scenario: The fifty-first
- **WHEN** a student saves a 51st attempt of a document
- **THEN** 50 remain, the oldest is gone and the response says one was removed

#### Scenario: The student is told before the oldest is removed
- **WHEN** a student who already has 50 attempts of a document finishes a practice of it
- **THEN** the screen says, before anything is saved, that saving removes the oldest attempt and the button names that action; the document's count is read with `GET practice-history?document_id=`

#### Scenario: A retry at the limit
- **WHEN** a submission already stored is sent again with 50 attempts
- **THEN** nothing is removed

### Requirement: Results stay out of logs and of other people's reach
No route, command or log SHALL give answers or results to anyone but the student. Deletion log lines SHALL carry identifiers only.

#### Scenario: Logs
- **WHEN** attempts are saved, read and deleted
- **THEN** no log line holds an option, a result or a score
