## MODIFIED Requirements

### Requirement: Dependent personal data is deleted with the account
The deletion SHALL remove, in one transaction, the account with its name, email, password hash and consent evidence, its enrolments, its explanation preferences in every subject, its conversations with their messages and message sources, and its saved practice attempts with their answers. Subjects, documents and topics SHALL remain.

#### Scenario: Nothing of the person remains in the tables
- **WHEN** the deletion succeeds
- **THEN** no row of any application table refers to the deleted account

#### Scenario: Conversations in subjects no longer visible
- **WHEN** the student had conversations in a subject they were unenrolled from
- **THEN** those are deleted as well

#### Scenario: Preferences of every subject
- **WHEN** the student had stored preferences in several subjects
- **THEN** all are deleted and the preferences of other students are unchanged

#### Scenario: The database refuses or is lost
- **WHEN** the deletion cannot be committed
- **THEN** the response is not a success and a refused deletion leaves every row as before

#### Scenario: Saved practice
- **WHEN** the student had saved practice attempts
- **THEN** they and their answers are deleted and those of other students are unchanged
