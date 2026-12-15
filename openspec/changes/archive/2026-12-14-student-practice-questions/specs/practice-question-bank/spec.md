## MODIFIED Requirements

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
