# metrics-student-eligibility Specification

## Purpose
Makes a student count in the aggregates a teacher reads (activity, topic ranking and learning signals) only after the operator approved the account, only from the approval onwards, and only through operator commands that audit every change without an email; the enrolled count is deliberately not conditioned, and nothing is approved by default.

## Requirements

### Requirement: Only the operator grants or revokes the eligibility of a student
A student account SHALL be *eligible for teacher metrics* only after the operator approves it with an operator command, and SHALL stop being eligible only when the operator revokes it. No HTTP route SHALL grant, revoke or return the eligibility, and no role served over HTTP (student, teacher, administrator) SHALL be able to write or read it. Registration, enrolment by a teacher, acceptance of the consent and any chat or practice activity SHALL NOT make an account eligible.

#### Scenario: A teacher cannot make an account eligible
- **WHEN** a teacher registers student accounts, enrols them in their subject and the accounts ask questions
- **THEN** none of those accounts is eligible

#### Scenario: No HTTP surface
- **WHEN** the API contract and the registered routes are inspected
- **THEN** no route grants, revokes or returns the eligibility, and a request by a student, a teacher or an administrator to any route cannot change it

#### Scenario: The application database role cannot write it
- **WHEN** the application database role tries to insert or delete an eligibility row
- **THEN** the database refuses and the privilege check of the operator and application roles reports no difference

#### Scenario: New and existing accounts start not eligible
- **WHEN** a student account is created, or exists before this capability
- **THEN** it is not eligible until the operator approves it

### Requirement: Operator commands approve and revoke by email
The operator SHALL be able to approve and to revoke a student account by email with `approve-student` and `revoke-student`, one at a time or as a batch read from standard input. A command SHALL accept only an existing student account and SHALL refuse anything else with one message that does not say which case it was. A repeat SHALL change nothing, and a batch SHALL be all or nothing, limited in size and reported by counts and line numbers, never by email.

#### Scenario: Approve a student
- **WHEN** the operator approves an existing student account
- **THEN** the account becomes eligible, the approval time is the database clock, the output states the result without printing the email, and one row is added to the operator audit

#### Scenario: Revoke a student
- **WHEN** the operator revokes an eligible student account
- **THEN** the account is no longer eligible and one row is added to the operator audit

#### Scenario: Repeating a command
- **WHEN** the operator approves an account that is already eligible, or revokes one that is not
- **THEN** nothing changes, no second audit row is written and the output says that nothing was changed

#### Scenario: Not a student account
- **WHEN** the operator approves an unknown email, a teacher or an administrator
- **THEN** the command is refused with one message that does not distinguish the cases, no row changes and the refusal is recorded without the email

#### Scenario: A batch with one wrong line
- **WHEN** a batch holds an email that is not a student account
- **THEN** no account of the batch changes and the output names the line numbers of the refused lines

#### Scenario: A batch with control characters or unusual line breaks
- **WHEN** a batch holds a line with a control character, a form feed, U+0085, U+2028 or U+2029, a NUL, or an email written in two spellings that differ only in case or surrounding spaces
- **THEN** lines are numbered by the line feed only (a carriage return before it is ignored; on a real standard input the platform's text layer also turns a lone carriage return into a line feed, and the numbering follows the stream), a line with a control character is refused like any other wrong line, two spellings of one address count once and the refused lines are named by their number in the file

#### Scenario: Input that is not text
- **WHEN** the standard input is not valid UTF-8
- **THEN** the command refuses it with a message that names no content, changes nothing and ends without a traceback

#### Scenario: A batch larger than the limit in characters
- **WHEN** the standard input holds more than the limit of characters that 500 emails can need
- **THEN** the command stops reading, changes nothing and says so, without reading the rest of the stream

#### Scenario: Concurrent commands
- **WHEN** two approvals, an approval and a revocation of the same student, or an approval and the deletion of the account run at the same time
- **THEN** an approval waits for an uncommitted deletion of the account and then skips it, every command ends with a normal result or a refusal, never an unhandled error or a partial batch, the table holds at most one row per student and the audit holds one row per change made

#### Scenario: A batch beyond the limit
- **WHEN** a batch holds more emails than the limit
- **THEN** it is refused before any change

#### Scenario: Nothing sensitive is printed or logged
- **WHEN** any command runs, succeeds or fails
- **THEN** no email, password, hash or SQL parameter appears in the output, the operator log line or the audit row

### Requirement: Teacher aggregates count eligible students only
Every aggregate that a teacher reads about their subject (the activity metrics, the topic ranking and the learning signals) SHALL be computed over eligible students only, including the active count and the minimum group; the enrolled count is the only exception and SHALL NOT depend on the eligibility. A student who is not eligible SHALL contribute nothing to any figure other than the enrolled count and SHALL NOT change whether a figure is shown or withheld.

#### Scenario: A class padded with controlled accounts
- **WHEN** a teacher enrols four accounts it controls, none eligible, each asking three questions, and one real eligible student who asks two
- **THEN** every figure is withheld, because only one eligible student contributes, and the teacher cannot recover the questions of the real student

#### Scenario: Enough eligible students
- **WHEN** five or more eligible students of a subject have asked questions in a week that has ended
- **THEN** the figures of that week are shown as before and count those students only

#### Scenario: Non-eligible accounts do not appear in the counts
- **WHEN** a subject has eligible and non-eligible enrolled students
- **THEN** the active count and the minimum group consider only the eligible ones, and the enrolled count counts every enrolled student

#### Scenario: The enrolled count does not reveal the approvals
- **WHEN** two subjects have the same enrolled students and differ only in which of them are eligible, or an enrolled student is approved or revoked
- **THEN** `enrolled_students` is the same in both, in the response with no whole week as well, and no field is a function of the enrolled count and the eligibility of a single account; the only dependence left is the shown or withheld state of the active count and of the figures, which depends on whether five or more eligible students asked (recorded in TD-114)

#### Scenario: Topics and signals
- **WHEN** the topic ranking or the learning signals are read for a subject whose students are not eligible
- **THEN** no topic count and no signal is shown for them

#### Scenario: The student's own data is unchanged
- **WHEN** a student who is not eligible reads their conversations, citations, practice or preferences
- **THEN** the behaviour is the same as before this capability

#### Scenario: The owner and the scope stay as they were
- **WHEN** a teacher reads the aggregates of a subject that is not theirs, or a student reads them
- **THEN** the answer is the same refusal as before, whatever the eligibility

### Requirement: Counting starts at the approval
A student's activity SHALL count only from the time the account was approved. Messages written before the approval SHALL NOT count. Approving an account SHALL NOT change any figure of a week that had already ended.

#### Scenario: Earlier messages do not count
- **WHEN** an eligible student asked questions before the approval and after it
- **THEN** only the questions after the approval count

#### Scenario: Approving does not change a past week
- **WHEN** the teacher reads a week that has ended, the operator then approves a student who asked questions in that week before the approval, and the teacher reads the same week again
- **THEN** both reads show the same figures

### Requirement: A revocation removes the student from every figure
After a revocation the student SHALL contribute to no figure, including those of past weeks, and a later approval SHALL start counting again from the new approval time, not from the earlier one.

#### Scenario: Revoke and approve again
- **WHEN** the operator revokes an eligible student and approves the same account later
- **THEN** the student counts nothing between the two operations and counts again only from the second approval

### Requirement: The eligibility follows the life of the account
The eligibility of a student SHALL be erased when the account is deleted and SHALL NOT be returned, shown or exported to the student, to a teacher or to an administrator. The operator audit SHALL keep only the account id, the kind of operation and the time.

#### Scenario: The account is deleted
- **WHEN** an eligible student deletes their account
- **THEN** the eligibility row is gone and the next aggregate no longer counts the student

#### Scenario: The eligibility is not visible
- **WHEN** the student or a teacher reads any response of the API
- **THEN** no field says whether an account is eligible

### Requirement: The capability does not enable anything
This capability SHALL NOT change the switches of the teacher metrics, of the topic ranking or of the learning signals, SHALL NOT call a model or a provider, and SHALL NOT make the use of real students acceptable.

#### Scenario: Switches off
- **WHEN** the switches are off, as by default
- **THEN** the routes behave as before and the eligibility has no visible effect
