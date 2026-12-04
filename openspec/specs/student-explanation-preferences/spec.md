# student-explanation-preferences Specification

## Purpose
Lets a student choose, for each subject they are enrolled in, how the assistant should explain, from closed options, and to see, change and delete that choice at any time. The assistant infers nothing and remembers nothing else about the student.

## Requirements

### Requirement: The capability is switched off by default and deletion stays reachable
The capability SHALL be controlled by the setting `STUDENT_PREFERENCES_ENABLED`, `false` by default. While it is off, reading and replacing preferences SHALL answer 404 to a student and the chat SHALL ignore any stored preference, but the two deletion routes SHALL keep working, so that a student can always remove what was stored. The role check runs first, so a teacher or an anonymous caller is refused the same way on or off.

#### Scenario: Switched off, read and replace
- **WHEN** a student reads or replaces preferences while the setting is off
- **THEN** the response is 404 and nothing is read or written

#### Scenario: Switched off, deletion
- **WHEN** a student deletes the preferences of an enrolled subject, or all of them, while the setting is off
- **THEN** the response is 204 and the rows are removed

#### Scenario: Stored rows while it is off
- **WHEN** rows exist and the setting is off
- **THEN** the chat prompt is the one built without preferences

#### Scenario: Role first
- **WHEN** a teacher or an anonymous caller uses any route, on or off
- **THEN** the response is 403 for the teacher and 401 for the anonymous caller in both cases

### Requirement: A preference is a choice from closed options
A preference SHALL consist of `answer_length` (`brief` or `detailed`) and `explanation_style` (`step_by_step` or `with_examples`), each optional. The database SHALL refuse any other value. No field SHALL accept free text, and a request with an unknown value, an unknown field or a wrong type SHALL be answered 422 without echoing the value.

#### Scenario: Valid choice
- **WHEN** a student sends `answer_length` `brief` and `explanation_style` `with_examples`
- **THEN** both are stored and returned

#### Scenario: Value outside the options
- **WHEN** a request carries `answer_length` `very_long`, an extra field `note` or a number where a string is expected
- **THEN** the response is 422 and nothing is stored

#### Scenario: The database refuses too
- **WHEN** a statement under the application role inserts a value outside the options
- **THEN** PostgreSQL refuses it

### Requirement: Preferences belong to one student and one subject
At most one record SHALL exist for a student and a subject. The student SHALL always be the owner of the token, no route SHALL take a student identifier, and the preferences of one subject SHALL never be read or applied in another subject.

#### Scenario: Two students in one subject
- **WHEN** two enrolled students store different choices for the same subject
- **THEN** each reads only their own and the chat of each uses only their own

#### Scenario: One student, two subjects
- **WHEN** a student stores different choices in two subjects
- **THEN** each subject returns and applies its own choice

#### Scenario: An identifier in the request
- **WHEN** a request carries another student's identifier in its path, query or body
- **THEN** it is ignored or refused and only the caller's record is affected

### Requirement: A student reads and replaces the preferences of an enrolled subject
`GET` and `PUT` on `/api/v1/subjects/{subject_id}/preferences` SHALL be available to a student enrolled in the subject and answer 200 with `subject_id`, `answer_length`, `explanation_style` and `updated_at`. `GET` returns both choices null and a null `updated_at` when none is stored. `PUT` replaces both choices, a missing key counts as null, and a request with both null leaves no record and answers 200 with the nulls.

#### Scenario: Nothing stored
- **WHEN** an enrolled student who never chose reads the preferences
- **THEN** the response is 200 with both choices null

#### Scenario: Replace and read
- **WHEN** a student replaces the choices and reads them
- **THEN** the `PUT` answered 200 with the stored values and the read returns exactly the same, with an `updated_at`

#### Scenario: A missing key
- **WHEN** a `PUT` sends only `answer_length`
- **THEN** `explanation_style` becomes null

#### Scenario: Both null
- **WHEN** a student sends both choices null
- **THEN** no record remains and the response is 200 with the nulls

#### Scenario: Not enrolled or unknown subject
- **WHEN** a student who is not enrolled, or any student for a subject that does not exist, reads or replaces
- **THEN** the response is 404 and nothing is read or written

#### Scenario: Wrong role
- **WHEN** a teacher uses the routes
- **THEN** the response is 403

#### Scenario: Anonymous
- **WHEN** no valid token is sent
- **THEN** the response is 401

### Requirement: Replacing preferences needs current consent
`PUT` SHALL be answered 403 `CONSENT_REQUIRED` when the student has no current consent, and that check SHALL come before the enrolment check, as in the chat. Reading and the two deletions SHALL NOT require consent, so a student who withdrew can still see and remove what is stored.

#### Scenario: Withdrawn consent
- **WHEN** a student who withdrew the consent calls `PUT`
- **THEN** the response is 403 `CONSENT_REQUIRED` and nothing is stored

#### Scenario: Consent before enrolment
- **WHEN** a student without current consent calls `PUT` for a subject where they are not enrolled
- **THEN** the response is 403 `CONSENT_REQUIRED`

#### Scenario: Reading and deleting after withdrawing
- **WHEN** the same student reads or deletes
- **THEN** the responses are 200 and 204

### Requirement: Preferences can be deleted for one subject or for all
`DELETE` on `/api/v1/subjects/{subject_id}/preferences` SHALL remove the caller's record of an enrolled subject and answer 204 also when none exists. `DELETE /api/v1/users/me/preferences` SHALL remove every record of the caller in every subject, answer 204 also when there is none, and touch nobody else's records. Both are available whatever the state of the consent and of the switch.

#### Scenario: One subject
- **WHEN** a student deletes the preferences of one subject
- **THEN** that record is gone and their records of other subjects are unchanged

#### Scenario: All subjects
- **WHEN** a student with records in three subjects deletes all of them
- **THEN** all three are removed and the records of other students are unchanged

#### Scenario: Delete all while replacing
- **WHEN** a delete-all and a `PUT` of the same student run together
- **THEN** neither fails, the rows committed before the deletion are removed and a `PUT` committed after it remains

#### Scenario: Not enrolled or teacher
- **WHEN** a non-enrolled student deletes the preferences of a subject, or a teacher uses either route
- **THEN** the response is 404 and 403 respectively

### Requirement: A record lasts until the student, the unenrolment or a deletion removes it
A record SHALL be kept until the student replaces or deletes it, or it is removed with the unenrolment of the student from that subject in the same transaction, or with the account or the subject. Withdrawal of the consent SHALL keep it without applying it while the chat is refused. After a re-enrolment the student SHALL start with no record.

#### Scenario: Unenrolment
- **WHEN** a teacher removes a student's enrolment
- **THEN** the student's record of that subject is removed with it and their other records stay

#### Scenario: Re-enrolment
- **WHEN** the student is enrolled again
- **THEN** no earlier choice is read or applied

#### Scenario: Account or subject deleted
- **WHEN** the account or the subject is deleted
- **THEN** its records are removed in the same transaction

### Requirement: Only the student sees preferences
No route, aggregate, metric, log line or error SHALL expose a preference to a teacher or another person. Logs SHALL hold identifiers only, never a choice.

#### Scenario: Teacher views
- **WHEN** a teacher reads activity, topics, signals or recommendations, or removes an enrolment
- **THEN** no figure or text derives from preferences

#### Scenario: Captured logs
- **WHEN** a record is written, replaced or deleted
- **THEN** the log holds no choice, email, name or token

### Requirement: Replacing is serialised with unenrolment, consent writes and account deletion
`PUT` SHALL take, in this order, the advisory lock of the student and the subject, then the shared lock of the user row, and only then check consent and enrolment and write, as the chat store step does. Unenrolment SHALL take the same advisory lock first. No statement SHALL hold a lock in a different order, so that the operations cannot deadlock.

#### Scenario: Unenrolment first
- **WHEN** an unenrolment and a `PUT` of the same student and subject run together and the unenrolment commits first
- **THEN** the `PUT` answers 404 and no record remains

#### Scenario: Replace first
- **WHEN** the `PUT` commits first
- **THEN** the unenrolment removes the record it wrote and none remains

#### Scenario: Withdrawal and replace
- **WHEN** a withdrawal and a `PUT` of the same student run together
- **THEN** the `PUT` is answered 403 `CONSENT_REQUIRED` or its record is stored before the withdrawal, never an unexpected failure

#### Scenario: Account or subject deleted while replacing
- **WHEN** the account is deleted while a `PUT` is in flight
- **THEN** the response is 401 and no record of that account remains; a deleted subject gives 404 and no record

#### Scenario: Unenrolment and account deletion
- **WHEN** a teacher's unenrolment of a student and the deletion of that student's account run together, in either order
- **THEN** both end with a documented answer, no deadlock occurs and no record of the student remains

#### Scenario: Two replacements
- **WHEN** two `PUT` of the same student and subject run together
- **THEN** one record remains with the values of the last one committed and neither answer is a failure

### Requirement: Writes are committed before the answer
`PUT` and both deletions SHALL commit explicitly before answering and answer 500 (refused write, nothing stored) or 503 (outcome unknown) on a database failure, and the unenrolment SHALL commit the removal of the record together with the removal of the enrolment.

#### Scenario: Refused commit
- **WHEN** the database refuses the commit
- **THEN** the response is not a success and the record is as before

### Requirement: Only the API database role reaches the preferences table
The table SHALL be created by the migrator role, closed by default, and granted to the API role only: `SELECT`, `INSERT` and `UPDATE` of the declared columns and `DELETE`. The worker and the command-line role SHALL have no privilege, and the privilege verifier SHALL pin the grants. Every deletion statement in the application SHALL carry a student predicate, checked on a best-effort basis by a syntax-tree test (it does not see SQL assembled at run time).

#### Scenario: Verified privileges
- **WHEN** the privilege verifier and the role-bound tests run
- **THEN** the API role can read, write and delete its table and the worker and CLI roles are refused

#### Scenario: A deletion without a student predicate
- **WHEN** a statement written with the usual constructs deletes from the table without constraining the student
- **THEN** the syntax-tree test fails

### Requirement: The migration is reversible
The migration SHALL create only the table with its constraints and indexes, and its downgrade SHALL drop only that table.

#### Scenario: Downgrade
- **WHEN** the migration is downgraded on a database with records
- **THEN** only this table is removed and no other table changes
