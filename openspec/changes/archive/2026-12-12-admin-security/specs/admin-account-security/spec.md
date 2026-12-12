# admin-account-security Specification

## Purpose

An administrator is protected by a second factor, can be recovered, disabled and signed out by the operator without SQL, and keeps the restrictions of the role `admin`. It resolves TD-097 for administrators; teachers and students are not affected.

## ADDED Requirements

### Requirement: An administrator signs in with two factors
`POST /api/v1/auth/login` for an `admin` SHALL, once the password is verified, answer 200 with a short-lived challenge and no access token. Only `POST /api/v1/auth/mfa/verify`, given that challenge and a valid current one-time code, SHALL issue the access token. Every failure SHALL give the same 401 body as a failed login.

#### Scenario: Password only is not enough
- **WHEN** an enrolled administrator sends the correct email and password
- **THEN** the response is 200 with a challenge, no `access_token` is present, and `GET /api/v1/users/me` with the challenge as bearer is 401

#### Scenario: Both factors
- **WHEN** the challenge is sent to the verify operation with the current code of that administrator
- **THEN** the response is 200 with an access token whose lifetime is the administrator lifetime, and `GET /api/v1/users/me` with it is 200

#### Scenario: Every failure is the same
- **WHEN** the password is wrong, the email is unknown, the account is disabled, the code is wrong or the challenge is invalid
- **THEN** the response is the generic 401 and it never says which of them it was

#### Scenario: Not enrolled
- **WHEN** an administrator with no enrolled factor sends the correct email and password
- **THEN** the response is the generic login 401 and no token or challenge is issued

#### Scenario: Wrong or reused code
- **WHEN** the code is wrong, belongs to another account, or is a code already accepted for that account
- **THEN** the response is 401, no access token is issued and the failure is counted for the account

#### Scenario: Teachers and students are unchanged
- **WHEN** a teacher or a student signs in with the correct email and password
- **THEN** the response is the access token of today, with no challenge and no code asked

#### Scenario: The challenge is not an access token
- **WHEN** a challenge is used as bearer on any protected operation, or an access token is sent to the verify operation
- **THEN** the response is 401

#### Scenario: The challenge expires
- **WHEN** the challenge is sent after its short lifetime
- **THEN** the response is 401 and the administrator signs in again from the password

### Requirement: The second factor cannot be guessed by repetition
After a configured number of consecutive failed codes for an account, the verify operation SHALL refuse that account for a limited time, even with a correct code, and SHALL answer with the generic 401 or with 429 and a `Retry-After` that reveal nothing about the account. A successful verification SHALL reset the counter. The limit SHALL hold across restarts and across processes.

#### Scenario: Lock after repeated failures
- **WHEN** wrong codes are sent for one account up to the limit and then the correct code is sent
- **THEN** the correct code is refused until the lock expires

#### Scenario: The lock belongs to the account
- **WHEN** the same client address sends wrong codes for one account and then a correct code for a different administrator
- **THEN** the second administrator signs in normally

#### Scenario: Restart does not clear the lock
- **WHEN** the application restarts while an account is locked
- **THEN** the account is still locked

### Requirement: The factor is provisioned and reset only by the operator
The second factor SHALL be provisioned and reset only by the administrative commands `admin-mfa-enroll` and `admin-mfa-reset`. No HTTP operation SHALL create, show, change or remove a factor. The secret SHALL be shown only by the command that provisions it, once, and SHALL NOT appear in logs, API responses, error messages or the database in clear text; a reset SHALL make every earlier code invalid and SHALL revoke the account's tokens.

#### Scenario: Enrollment
- **WHEN** the operator enrolls an existing administrator
- **THEN** the command prints the provisioning data once, the next sign-in of that administrator asks for a code, and the exit code is 0

#### Scenario: Enrollment of another role
- **WHEN** the command is run for a teacher, a student or an unknown email
- **THEN** nothing changes and the exit code is non-zero

#### Scenario: Reset
- **WHEN** the operator resets the factor of an administrator
- **THEN** codes of the previous factor are refused, tokens issued before are refused, and the administrator cannot sign in until it is enrolled again

#### Scenario: No HTTP path
- **WHEN** any authenticated caller, of any role, looks for an operation that reads or changes a factor
- **THEN** none exists in the API contract and the application database role cannot write the columns that define it

### Requirement: An administrator can be recovered, disabled and signed out by the operator
The operator SHALL be able, with administrative commands and without SQL, to reset the password of an administrator, disable it, enable it again and revoke all its tokens. Each command SHALL accept only role `admin` and leave every other account unchanged. Password reset, factor reset and disabling SHALL revoke the account's tokens. Revoking the tokens of an administrator SHALL also clear any lock of its second factor.

#### Scenario: Password reset
- **WHEN** the operator resets the password of an administrator with a valid new password
- **THEN** the old password is refused, the new one is accepted as the first factor, and earlier tokens are refused

#### Scenario: Disable
- **WHEN** the operator disables an administrator that has a valid token
- **THEN** the token is refused on its next use, a new sign-in with the correct password and code is refused with the generic 401, and the account row, its data and its audit trail remain

#### Scenario: Enable
- **WHEN** the operator enables a disabled administrator
- **THEN** the administrator can sign in again with both factors, and tokens issued before the disabling stay refused

#### Scenario: Revoking sessions clears the factor lock
- **WHEN** the operator revokes the tokens of an administrator whose second factor is locked after repeated failures
- **THEN** the failure counter and the lock are cleared, every earlier token is refused, and the administrator can verify a code again

#### Scenario: No secret is printed
- **WHEN** any of the commands succeeds or fails
- **THEN** the output contains no password, hash or secret

#### Scenario: Wrong role or missing account
- **WHEN** any of the commands names a teacher, a student or an email that does not exist
- **THEN** the exit code is non-zero, nothing changes and the message does not reveal which of the two cases it is

#### Scenario: The last administrator
- **WHEN** the operator disables or resets the only administrator
- **THEN** the command succeeds, because `create-admin` can always create another one

### Requirement: The restrictions of the role admin are conserved
Nothing in this capability SHALL widen what an administrator reaches. An administrator SHALL still get 403 on every course operation, SHALL be admitted only to the operations on its own account and to those declared for `admin`, and SHALL still be created only by `create-admin`. Deleting its own account with its password SHALL keep working.

#### Scenario: Course data is still refused
- **WHEN** an administrator that has signed in with both factors calls any operation on subjects, documents, topics, enrollments, conversations, chat, preferences or activity
- **THEN** the response is 403 and nothing is read, changed or sent to the model

#### Scenario: A new route is classified
- **WHEN** a route of this change is added without declaring the roles it admits
- **THEN** the test suite fails

#### Scenario: Self-deletion
- **WHEN** an administrator deletes its own account with the current password
- **THEN** the account is removed and its tokens are refused

### Requirement: The administrator token is short-lived and cannot be renewed silently
Access tokens of administrators SHALL have a lifetime of its own, shorter than the general one, and no operation SHALL extend a token without both factors.

#### Scenario: Lifetime
- **WHEN** an administrator signs in with both factors
- **THEN** `expires_in` equals the administrator lifetime and a token past that time is refused

### Requirement: The factor leaves no sensitive trace
Passwords, hashes, secrets, challenges, one-time codes, tokens and emails SHALL NOT appear in logs, error bodies or command output of any operation of this capability; log lines SHALL carry at most the account identifier and the result.

#### Scenario: Captured logs
- **WHEN** successful and failed sign-ins, verifications, locks and every command run with log capture
- **THEN** no captured line contains any of those values
