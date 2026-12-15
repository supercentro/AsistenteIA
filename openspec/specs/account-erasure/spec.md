# account-erasure Specification

## Purpose
Lets a signed-in person delete their own account and the personal data that depends on it, without touching anyone else's data and without claiming to erase what the system cannot erase.

## Requirements

### Requirement: A person deletes only their own account
`DELETE /api/v1/users/me` SHALL delete the account of the token's owner, once their current password is verified, and answer 204. It SHALL take no identifier from the request.

#### Scenario: Student deletes the account
- **WHEN** an authenticated student calls the operation with their password
- **THEN** the response is 204 and the account no longer exists

#### Scenario: Unauthenticated
- **WHEN** no valid token is sent
- **THEN** the response is 401 and nothing is deleted

#### Scenario: Other people are untouched
- **WHEN** one student deletes the account while other students share its subjects
- **THEN** their accounts, enrolments and conversations are unchanged

#### Scenario: An identifier in the request
- **WHEN** the request carries another user's identifier in its query or body
- **THEN** it is ignored and only the caller's account is affected

### Requirement: Deletion requires the current password
The request SHALL carry the caller's current password in its body (1 to 128 characters). A wrong password SHALL be answered 403 with code `PASSWORD_CONFIRMATION_FAILED` and delete nothing. No database row lock SHALL be held while the password is verified.

#### Scenario: Wrong password
- **WHEN** an authenticated user sends a password that is not theirs
- **THEN** the response is 403 `PASSWORD_CONFIRMATION_FAILED`, nothing is deleted and the token keeps working

#### Scenario: Another user's password
- **WHEN** an authenticated user sends another account's password
- **THEN** the response is 403 and both accounts remain

#### Scenario: Missing or invalid password
- **WHEN** the body or the password is missing, empty, longer than 128 characters or not a string
- **THEN** the response is 422 without echoing the value and nothing is deleted

### Requirement: Password attempts are limited per account
Deletion attempts SHALL be limited per authenticated account by `ACCOUNT_DELETE_RATE_LIMIT` (default `5/minute`, validated like the other limits) and answered 429 with `Retry-After` beyond it. Every request with a well-formed body SHALL count, whether the password is right or not.

#### Scenario: Repeated attempts
- **WHEN** one account exceeds the limit of attempts, from one or several addresses
- **THEN** the response is 429 and nothing is deleted, while other accounts are not limited by it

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

### Requirement: Withdrawn consent does not block deletion
A person SHALL be able to delete the account whatever the state of their consent.

#### Scenario: Delete after withdrawing
- **WHEN** a student who withdrew deletes the account with their password
- **THEN** the response is 204

### Requirement: A teacher who owns subjects cannot delete the account
A teacher who owns at least one subject SHALL receive 409 and nothing SHALL change. A teacher with no subject SHALL be able to delete the account.

#### Scenario: Teacher with a subject
- **WHEN** a teacher who owns a subject calls the operation
- **THEN** the response is 409 and the account, the subject and its students' data are unchanged

#### Scenario: Teacher without subjects
- **WHEN** a teacher with no subject calls the operation
- **THEN** the response is 204

### Requirement: A deleted account cannot act
Tokens of a deleted account SHALL be answered 401. Registering the same email again SHALL create a new account with none of the earlier data.

#### Scenario: Old token
- **WHEN** a token issued before the deletion is used, including to delete again
- **THEN** the response is 401

#### Scenario: Same email later
- **WHEN** the same email registers again
- **THEN** the new account has no consent, enrolment or conversation

### Requirement: Concurrent activity neither resurrects data nor fails unexpectedly
Operations that run at the same time as a deletion SHALL leave no row referring to the deleted account and SHALL be answered with a documented error, never an unexpected failure.

#### Scenario: Chat turn in flight
- **WHEN** the account is deleted while an answer is being generated
- **THEN** the turn is not stored and the chat request is answered 401

#### Scenario: Deletion while the turn is being stored
- **WHEN** the deletion arrives while a turn is being committed
- **THEN** it waits and then removes that turn too

#### Scenario: Teacher enrols the person being deleted
- **WHEN** an enrolment of that account races with its deletion
- **THEN** no enrolment survives and the teacher's request is answered as for an unknown account

#### Scenario: Teacher creates a subject while deleting the account
- **WHEN** the two requests race
- **THEN** either the deletion is refused with 409 or the creation is refused as unauthenticated

#### Scenario: Two deletions at once
- **WHEN** two deletion requests of the same account arrive together
- **THEN** one is answered 204 and the other 401

#### Scenario: Chat request that has not reached the provider
- **WHEN** the account is deleted while a chat request is being prepared
- **THEN** it is answered 401, not as a lack of enrolment or conversation

#### Scenario: Material deleted at the same time
- **WHEN** a document or a subject whose chunks the account's answers cite is deleted while the account is deleted
- **THEN** no row of the account remains once both have succeeded, and a request that could not complete is answered with a documented error

#### Scenario: Consent recorded while the account is being deleted
- **WHEN** an acceptance or a withdrawal races with the deletion of the same account
- **THEN** it is stored before the deletion or answered 401, never an unexpected failure

### Requirement: Teacher statistics reflect the deletion
Statistics computed on read SHALL no longer count the deleted person's activity. The deletion SHALL NOT record who left in any subject.

#### Scenario: Next read
- **WHEN** a teacher reads statistics after a student deleted the account
- **THEN** the figures are computed without that student and the minimum group still applies

### Requirement: One account per deletion
A deletion SHALL affect exactly the one account of the caller; any other outcome SHALL be rolled back and reported as a failure.

#### Scenario: Two accounts side by side
- **WHEN** one of two students with the same subjects and conversations deletes the account
- **THEN** exactly one account is removed and every row of the other remains

#### Scenario: Unexpected number of rows
- **WHEN** the deletion finds no account
- **THEN** nothing is committed and the response is 401

### Requirement: Only the declared privilege makes deletion possible
The API database role SHALL gain deletion of `users` and no other deletion; no other runtime role SHALL gain it. Deleting dependent rows SHALL NOT require further grants.

#### Scenario: Verified privileges
- **WHEN** the privilege verifier and the role-bound tests run
- **THEN** the API role can delete a user, the worker and CLI roles cannot, and the API role still cannot delete messages or sources directly

### Requirement: Deletion leaves no personal values in logs
The application SHALL log the deletion with the account identifier only, after it has been committed.

#### Scenario: Captured logs
- **WHEN** an account is deleted or the deletion is refused
- **THEN** the application logs hold no name, email, password, hash, token or message text
