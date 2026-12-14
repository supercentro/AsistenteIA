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
Every read and write SHALL be limited to subjects the caller teaches. A foreign, unknown or malformed subject, document, topic or question identifier SHALL give the same `404`. No student route SHALL return a question.

#### Scenario: Another teacher's subject
- **WHEN** a teacher generates, lists, edits, publishes or deletes under a subject they do not own
- **THEN** the response is `404`, nothing changes and no model call is made

#### Scenario: Identifiers that do not belong together
- **WHEN** a teacher names a document, topic or question of another subject under their own subject
- **THEN** the response is `404`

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
A generation call SHALL carry fixed instructions, the selected fragments and the number of questions, and nothing that identifies a person, a subject, a document or a topic. Fragment text SHALL be neutralised like the chat's context.

#### Scenario: What reaches the model
- **WHEN** a generation is made
- **THEN** the call holds no name, address, identifier, subject name, file name or topic title

#### Scenario: A fragment that imitates the delimiters
- **WHEN** a fragment contains the closing tag of the context block
- **THEN** it cannot close the block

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
