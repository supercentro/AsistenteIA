# student-practice Specification

## Purpose
Lets an enrolled student test themselves with the questions their teacher published, without the system keeping anything about their answers.

## Requirements

### Requirement: Student practice is off unless both switches are on
The system SHALL answer `404` on every student practice route unless the practice questions and the student practice are both switched on; both are off by default. Authentication and the role check SHALL come first.

#### Scenario: Off by default
- **WHEN** an enrolled student calls a practice route and neither switch is set
- **THEN** the response is `404`

#### Scenario: Only one switch on
- **WHEN** only one of the two switches is set
- **THEN** the response is `404`

#### Scenario: Without current consent
- **WHEN** an enrolled student has not accepted the current policy version, or has withdrawn it
- **THEN** the response is `403` with code `CONSENT_REQUIRED` and no question is returned

#### Scenario: Other roles
- **WHEN** a teacher, an administrator or an anonymous caller calls a student practice route
- **THEN** the response is `403`, `403` or `401`, with the switches on or off

### Requirement: Only an enrolled student reads the questions of a subject
Every read SHALL be limited to subjects the caller is enrolled in, and to documents of that subject. A foreign, unknown or malformed subject or document identifier SHALL give the same `404`.

#### Scenario: Not enrolled
- **WHEN** a student reads the practice of a subject they are not enrolled in
- **THEN** the response is `404`

#### Scenario: Unenrolled afterwards
- **WHEN** a student is removed from a subject and reads its practice again
- **THEN** the response is `404`

#### Scenario: A document of another subject
- **WHEN** an enrolled student names a document of another subject under their own
- **THEN** the response is `404`

### Requirement: Only published questions are shown
The system SHALL return to a student only questions that are `published` at the moment of reading, and SHALL list only documents with at least one. A draft SHALL NOT appear in any field, count or error.

#### Scenario: Drafts are invisible
- **WHEN** a document has two published questions and three drafts
- **THEN** the list counts two and the reading returns those two

#### Scenario: Only drafts
- **WHEN** a document has only drafts
- **THEN** it is not listed and reading it gives `404`

#### Scenario: Withdrawn
- **WHEN** the teacher unpublishes or edits a question
- **THEN** the next reading does not return it

#### Scenario: Deleted material
- **WHEN** the teacher deletes the document
- **THEN** it is not listed and reading it gives `404`

### Requirement: A student receives only what practising needs
A question SHALL carry its identifier, its revision, text, four options, the correct option, the explanation, the topic it was generated from when it has one and, for each source, the page and a fragment of at most 300 characters. It SHALL NOT carry state, dates or anything about the teacher or other students.

#### Scenario: Fields of a question
- **WHEN** an enrolled student reads the questions of a document
- **THEN** each one holds exactly those fields

### Requirement: The answer stays in the browser
The interface SHALL check an answer without any request. Nothing about answers or results SHALL be stored in the browser beyond the page or logged, and nothing SHALL be sent unless the student saves the practice (capability `practice-assessment`).

#### Scenario: Answering
- **WHEN** the student chooses an option and checks it
- **THEN** no request is made and the page says whether it is right, the right option, the explanation and the source

#### Scenario: Leaving the page
- **WHEN** the student leaves the page and returns
- **THEN** no earlier answer or result is shown

#### Scenario: Saving not offered
- **WHEN** the practice history switch is off
- **THEN** no action to save is shown and no route receives an answer

### Requirement: The visit has a summary
After at least one answer the interface SHALL show the number of questions answered, right and wrong, and the percentage of right answers rounded to a whole number. Each question SHALL count once. The summary SHALL be of the current visit only.

#### Scenario: Counting
- **WHEN** the student has answered three questions and two are right
- **THEN** the summary shows 3 answered, 2 right, 1 wrong and 67 %

#### Scenario: Starting again
- **WHEN** the student starts the practice again
- **THEN** every count is empty

### Requirement: Review suggestions follow fixed rules
The interface SHALL derive suggestions only from the answers of the visit, without any model or request: the topics with a wrong answer, with their figures and pages, and the pages and fragments of the wrong answers.

#### Scenario: Material to review
- **WHEN** there are wrong answers
- **THEN** their pages and fragments are listed once each, in page order, also for questions without a topic

#### Scenario: Nothing wrong
- **WHEN** every answer is right
- **THEN** no topic and no page is suggested

### Requirement: A suggestion says how little it knows
A listed topic SHALL be marked as worth reinforcing only with at least 3 answered questions of it and half of them wrong or more; otherwise it SHALL be marked for a look. With fewer than 3 answered, the summary SHALL say that there are too few to conclude anything. The text SHALL speak of this practice, never of the student's ability.

#### Scenario: Enough answers, mostly wrong
- **WHEN** 2 of 3 answered questions of a topic are wrong
- **THEN** the topic is marked as worth reinforcing

#### Scenario: Small sample
- **WHEN** the only answered question of a topic is wrong
- **THEN** the topic is marked for a look, with the notice of too few answers

#### Scenario: Enough answers, mostly right
- **WHEN** 1 of 3 answered questions of a topic is wrong
- **THEN** the topic is marked for a look and nothing is said about too few answers

### Requirement: The practice screen says what it is and can be used by everyone
The screen SHALL say that the questions are generated with AI and reviewed by the teacher, that they are practice without a grade and that the answers are not saved unless the student saves the practice. It SHALL be usable with a keyboard, announce the result to assistive technology, fit 320 px and show text as plain text.

#### Scenario: Keyboard
- **WHEN** the student answers and moves to the next question using only the keyboard
- **THEN** it works and the focus stays in a sensible place

#### Scenario: Text that looks like markup
- **WHEN** a question holds `<b>` or a link written as text
- **THEN** it is shown literally and nothing is clickable

#### Scenario: Last question
- **WHEN** the student checks the last question with the keyboard and presses Enter again
- **THEN** the answers are kept and the focus is on the summary

#### Scenario: Nothing published
- **WHEN** the subject has no published question
- **THEN** the screen says so
