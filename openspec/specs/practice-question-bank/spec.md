# practice-question-bank Specification

## Purpose
Lets the teacher who owns a subject build a reviewed bank of practice questions grounded in the subject's material.

## Requirements

### Requirement: The capability is off unless switched on
The system SHALL answer `404` on every practice-question route when the capability is off, which is the default. The role check SHALL come first.

#### Scenario: Off by default
- **WHEN** the owning teacher calls any practice-question route and the switch is not set
- **THEN** the response is `404` and no model call is made

#### Scenario: A student cannot tell whether it is on
- **WHEN** a student or an anonymous caller calls a practice-question route
- **THEN** the response is `403` or `401` respectively, with the switch on or off

### Requirement: Only the owning teacher reaches the bank of a subject
Every read and write SHALL be limited to subjects the caller teaches. A foreign, unknown or malformed subject, document, topic or question identifier SHALL give the same `404`. No route of the bank SHALL be open to a student; students read published questions only through the routes of `student-practice`.

#### Scenario: Another teacher's subject
- **WHEN** a teacher generates, lists, edits, publishes or deletes under a subject they do not own
- **THEN** the response is `404`, nothing changes and no model call is made

#### Scenario: Identifiers that do not belong together
- **WHEN** a teacher names a document, topic or question of another subject under their own subject
- **THEN** the response is `404`

#### Scenario: A student on the teacher's routes
- **WHEN** an enrolled student calls a route of the bank
- **THEN** the response is `403`

### Requirement: Questions are generated from one ready document
The owning teacher SHALL be able to request 1 to 10 questions (default 5) from one `ready` document, or from one topic of it. Only fragments of that selection SHALL be sent to the model, within a fixed limit of fragments and characters. Document names and topic titles SHALL NOT be sent.

#### Scenario: Successful generation
- **WHEN** the teacher requests 5 questions from a ready document and the model returns 5 valid ones
- **THEN** 5 drafts are stored and returned, each with its source fragments and pages

#### Scenario: The list is read while a generation is in progress
- **WHEN** the page reads the bank after the drafts were stored but before the generation answered
- **THEN** each question is shown once

#### Scenario: Choosing a topic
- **WHEN** the owning teacher lists the questions of a document that has topics
- **THEN** the list offers each topic with its identifier, title and page range

#### Scenario: Generation from a topic
- **WHEN** the teacher names a topic of the document
- **THEN** every stored source is a fragment of a page inside that topic's range

#### Scenario: Nothing to generate from
- **WHEN** the document is not `ready`, or the selection has no fragment
- **THEN** the response is `409` and no model call is made

#### Scenario: Count out of range
- **WHEN** the requested count is below 1 or above 10
- **THEN** the response is `422` and no model call is made

### Requirement: Each question is traceable to its origin
Every question SHALL keep its document and its source fragments with their pages. One generated from a topic SHALL also keep the title and page range that the topic had then. Later changes of the topics SHALL NOT rewrite that record.

#### Scenario: Generated from a topic
- **WHEN** a question is generated from a topic and the topics are later renamed or replaced
- **THEN** the question still shows the title and pages it was generated from

#### Scenario: Generated from the whole document
- **WHEN** a question is generated without a topic
- **THEN** it shows its document and source pages and no topic

### Requirement: Only the fragments and the count are sent to the model
A generation call SHALL carry fixed instructions, the selected fragments and the number of questions, and nothing that identifies a person, a subject, a document or a topic. No fragment SHALL be able to close or open the context block or to imitate the label of a fragment. A fragment that attempts neither SHALL be sent with its brackets, digits and symbols as stored.

#### Scenario: What reaches the model
- **WHEN** a generation is made
- **THEN** the call holds no name, address, identifier, subject name, file name or topic title

#### Scenario: A fragment that imitates the delimiters
- **WHEN** a fragment contains the closing tag of the context block, also in a compatibility or invisible-character form
- **THEN** it cannot close the block

#### Scenario: A fragment that imitates a label
- **WHEN** a fragment contains text in the form of a fragment label
- **THEN** it cannot be read as a label

#### Scenario: Code and formulas
- **WHEN** a fragment holds `a[4]`, `[1, 2]`, `x²` or `2ⁿ` and attempts no delimiter or label
- **THEN** the call holds those characters unchanged

### Requirement: A generated question is stored only if it is well formed and grounded
The system SHALL store a generated question only when it has a non-blank text, exactly four distinct non-blank options, exactly one correct option, a non-blank explanation, at least one source among the fragments sent, and every field within its length limit. It SHALL report how many were discarded.

#### Scenario: Some items are invalid
- **WHEN** the model returns valid and invalid items
- **THEN** only the valid ones are stored and the response states the number discarded

#### Scenario: A citation of a fragment that was not sent
- **WHEN** an item names no fragment, or only fragments outside those sent
- **THEN** that item is discarded

#### Scenario: Nothing usable
- **WHEN** the output is not readable or no item is valid
- **THEN** the response is `502` and nothing is stored

#### Scenario: Instructions inside the material
- **WHEN** a fragment contains text that asks the model to change its task
- **THEN** the output is still accepted only through the same validation and only as drafts

### Requirement: A failed generation stores nothing
A timeout, provider error or blocked answer SHALL give an error response with no stored question, within the configured time and request limits of one model call.

#### Scenario: Provider unavailable
- **WHEN** the model call times out or the provider fails
- **THEN** the response is `502`, no question is stored and the logs hold no document text

#### Scenario: The document is deleted while generating
- **WHEN** the document is deleted before the drafts are stored
- **THEN** the response is `404` and nothing is stored

### Requirement: Generation is limited
The system SHALL limit generation requests per teacher account (default 5 per minute) and the questions kept per document (at most 100).

#### Scenario: Too many requests
- **WHEN** the teacher exceeds the rate limit
- **THEN** the response is `429` and no model call is made

#### Scenario: The document is full
- **WHEN** the stored questions plus the requested count would exceed 100
- **THEN** the response is `409` and no model call is made

### Requirement: The teacher reviews questions before they are published
A question SHALL be `draft` or `published`. Only an explicit publish SHALL publish it. An edit SHALL apply the same field rules as generation, keep the sources, and return the question to `draft`. A write based on an outdated revision SHALL be refused.

#### Scenario: The model cannot publish
- **WHEN** the model output asks for a question to be published
- **THEN** it is stored as a draft

#### Scenario: Publish and unpublish
- **WHEN** the owning teacher publishes a draft, then unpublishes it
- **THEN** its state is `published`, then `draft`

#### Scenario: Editing a published question
- **WHEN** the teacher edits a published question
- **THEN** it becomes a `draft` with the new text

#### Scenario: Invalid edit
- **WHEN** an edit leaves fewer than four distinct options or no valid correct option
- **THEN** the response is `422` and the question is unchanged

#### Scenario: Stale revision
- **WHEN** a write carries a revision that is no longer current
- **THEN** the response is `409` and the question is unchanged

#### Scenario: Delete
- **WHEN** the owning teacher deletes a question
- **THEN** it and its source links are removed

### Requirement: Questions do not outlive their material
Deleting a document SHALL delete every question generated from it, draft or published.

#### Scenario: Document deleted
- **WHEN** the teacher deletes a document that has questions
- **THEN** none of them is listed afterwards

### Requirement: The model is asked for a structured answer
A generation call SHALL ask the provider for an answer that follows a fixed structure describing a list of questions. The answer SHALL still be validated by the system as untrusted input. The chat SHALL NOT ask for a structure.

#### Scenario: What is asked
- **WHEN** a generation is made
- **THEN** the call carries the fixed description of the structure, which names nothing of the person, subject, document or topic

#### Scenario: The provider does not respect the structure
- **WHEN** the answer is not a readable list of questions
- **THEN** the response is `502` and nothing is stored

#### Scenario: Chat
- **WHEN** a student asks in the chat
- **THEN** the call is made as before

### Requirement: An answer that repeats the instructions is refused
The system SHALL refuse the whole generation when the answer, inside or outside the list, repeats a sentence of the fixed instructions, ignoring letter case and spacing.

#### Scenario: Instructions copied into a question
- **WHEN** a field of a question holds a sentence of the fixed instructions
- **THEN** the response is `502` and nothing is stored

#### Scenario: Instructions copied before the list
- **WHEN** the answer copies the instructions and then gives questions
- **THEN** the response is `502` and nothing is stored

### Requirement: The order of the options does not depend on the model
Before storing a generated question the system SHALL put its four options in a random order and keep the correct one marked. Later edits SHALL keep the order the teacher sees.

#### Scenario: Shuffled draft
- **WHEN** the model marks an option as correct and the draft is stored
- **THEN** the same text is marked correct, wherever it was placed

#### Scenario: Editing
- **WHEN** the teacher saves an edit
- **THEN** the options stay in the order sent

### Requirement: A generation does not add a question the bank already holds
The system SHALL leave out a generated question whose text equals that of a question of the same document, or of another one in the same answer, ignoring letter case, accents, sentence punctuation and spacing. Signs that carry meaning in code or formulas SHALL count. The response SHALL report how many were left out for this reason, apart from the discarded ones.

#### Scenario: Already in the bank
- **WHEN** the model returns a question whose text the bank of the document holds, draft or published
- **THEN** it is not stored and the response counts it as a duplicate

#### Scenario: Everything is a duplicate
- **WHEN** every valid question is already in the bank
- **THEN** the response is `201` with no question and the number of duplicates

#### Scenario: Code is not punctuation
- **WHEN** two questions differ only in an operator, such as `i++` and `i--`
- **THEN** both are stored

#### Scenario: Another document
- **WHEN** the same text exists only in the bank of another document or subject
- **THEN** the question is stored

### Requirement: An option that only refers to other options is refused
The system SHALL discard a generated item when one of its options consists only of a reference to other options, from a fixed list of Spanish and English forms, ignoring letter case, accents, spacing and final punctuation. An option that merely contains those words inside a longer statement SHALL be kept.

#### Scenario: All of the above
- **WHEN** an option of a generated item is "Todas las anteriores." or "None of the above"
- **THEN** the item is not stored and is counted as discarded

#### Scenario: A statement that uses the same words
- **WHEN** an option is "Elimina todas las filas anteriores a una fecha"
- **THEN** the item is kept

#### Scenario: The teacher's own edit
- **WHEN** the teacher edits a question and writes such an option
- **THEN** the edit is accepted

### Requirement: A generated item with a link is refused
The system SHALL discard a generated item when its question, an option or its explanation holds a link written with a scheme and `://`, with `www.` or with `mailto:`. It SHALL NOT rewrite the text.

#### Scenario: A planted link
- **WHEN** a generated explanation holds `http://notas.ejemplo.invalid`
- **THEN** the item is not stored and is counted as discarded

#### Scenario: Every item has one
- **WHEN** all the items of an answer are discarded
- **THEN** the response is `502` and nothing is stored

#### Scenario: A name with a dot
- **WHEN** a field holds `Node.js` or `main.py`
- **THEN** the item is kept

#### Scenario: The teacher's own edit
- **WHEN** the teacher adds a link while editing
- **THEN** the edit is accepted
