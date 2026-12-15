## MODIFIED Requirements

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
