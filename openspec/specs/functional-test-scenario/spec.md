# functional-test-scenario Specification

## Purpose
How the synthetic functional test scenario is built and kept on the experimental stack: two [PRUEBA] subjects with fictitious teachers and students, bounded in size, labelled as test data and removable without touching other data, with a guide per role that lists the expected result of each functionality.

## Requirements

### Requirement: The functional test scenario is synthetic, bounded and removable
The scenario SHALL use only addresses of `@seed.example.com`, subjects whose name starts with `[PRUEBA]`, the existing synthetic accounts, a fresh verified backup taken before the first write, and at most 10 provider calls in its step (one generation per document, no automatic retry). Nothing outside the `[PRUEBA]` subjects SHALL be changed, and every loader SHALL stop at the first unexpected answer.

#### Scenario: An address outside the synthetic domain
- **WHEN** a loader meets an account whose address does not end in `@seed.example.com`
- **THEN** it refuses to run and writes nothing

#### Scenario: The provider fails
- **WHEN** a generation returns an error or 429
- **THEN** the loader stops, no retry is made and the failure is reported with the counted calls

#### Scenario: The scenario is removed
- **WHEN** the owner deletes the two `[PRUEBA]` subjects with their teachers
- **THEN** the scenario's documents, questions, conversations and saved practice of those subjects disappear and the `[EAV]` and personal data are untouched

### Requirement: Each role has a test guide with expected results
The change SHALL deliver a guide that lists, for the administrator, a teacher and a student, the steps and the expected result of each of the twelve functionalities, stating which figures appear only after the week closes.

#### Scenario: A teacher figure before the week closes
- **WHEN** the guide describes a teacher aggregate fed by activity of the current open week
- **THEN** it says that the figure appears only one hour after the following Sunday ends (UTC)
