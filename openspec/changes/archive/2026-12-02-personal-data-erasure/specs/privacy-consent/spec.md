# Spec Delta

## ADDED Requirements

### Requirement: Consent can be withdrawn
`DELETE /api/v1/users/me/consent` SHALL, for the token's owner who holds an accepted version, store that version as the withdrawn version with the server time of the withdrawal, empty the accepted version, keep the acceptance time, delete no other data, commit before answering and answer 200 with the updated profile.

#### Scenario: Withdraw
- **WHEN** a user with current consent withdraws it
- **THEN** the response is 200 with `consent_withdrawn_at` set, `consent_version` empty and `consent_accepted_at` unchanged, and the withdrawn version is stored

#### Scenario: Withdraw an outdated acceptance
- **WHEN** a user whose accepted version is no longer the current one withdraws
- **THEN** that version is the one stored as withdrawn

#### Scenario: The withdrawn version is not published
- **WHEN** any response returns the profile
- **THEN** it does not contain the withdrawn version

#### Scenario: Conversations are kept
- **WHEN** a student withdraws
- **THEN** their conversations, messages and enrolments are unchanged

#### Scenario: Repeated or without consent
- **WHEN** the user holds no accepted version, because they had already withdrawn or never accepted
- **THEN** the response is 200 and nothing stored changes

#### Scenario: Unauthenticated
- **WHEN** no valid token is sent
- **THEN** the response is 401 and nothing is stored

#### Scenario: Isolation between users
- **WHEN** one user withdraws
- **THEN** other users' consent is unchanged

#### Scenario: The database refuses the write
- **WHEN** the withdrawal cannot be committed
- **THEN** the response is not a success

#### Scenario: Withdrawal while an acceptance is being stored
- **WHEN** a withdrawal and an acceptance of the same account arrive together
- **THEN** the stored state is that of the one applied last and each response shows what was stored by its own request

#### Scenario: Accept again
- **WHEN** the user accepts the current version after withdrawing
- **THEN** the version and acceptance time are new and the withdrawal time and withdrawn version are empty

#### Scenario: Code that predates the withdrawal
- **WHEN** only the accepted version is compared with the current one, as the earlier release does
- **THEN** a user who withdrew does not have valid consent

### Requirement: A withdrawal stops the chat from then on
After a committed withdrawal the chat SHALL refuse the student with 403 `CONSENT_REQUIRED` and SHALL send nothing of a new request to the provider. A turn in flight SHALL NOT be stored. The withdrawal SHALL be logged with the account identifier only, after it has been committed. It SHALL NOT be presented as recalling what was already sent, nor as stopping teacher statistics from counting earlier activity.

#### Scenario: New question
- **WHEN** a student who withdrew sends a question
- **THEN** the response is 403 `CONSENT_REQUIRED`, the provider is not called and nothing is stored

#### Scenario: Withdrawal before the provider call
- **WHEN** the withdrawal is committed while a request is still waiting to call the provider
- **THEN** the provider is not called and the request is answered 403 `CONSENT_REQUIRED`

#### Scenario: Withdrawal during generation
- **WHEN** the withdrawal is committed while an answer is being generated
- **THEN** the chat request is answered 403 `CONSENT_REQUIRED` and nothing of the turn is stored

#### Scenario: Reading and deleting remain
- **WHEN** a student who withdrew lists or deletes their conversations
- **THEN** the operation behaves as before the withdrawal

#### Scenario: Refused commit leaves no log line
- **WHEN** the withdrawal cannot be committed
- **THEN** no log line says that consent was withdrawn

#### Scenario: A refused re-acceptance leaves no log line
- **WHEN** an acceptance cannot be committed
- **THEN** no log line says that consent was recorded, because a restore is repaired from those lines

## MODIFIED Requirements

### Requirement: Current consent is the usage condition for later features
A user SHALL be considered to have valid consent only when the stored accepted version equals the configured current version; a withdrawal empties that version. Enforcing this in chat belongs to the chat change and is not enforced by any endpoint of this change.

#### Scenario: Consent state evaluation
- **WHEN** a user has no consent, an outdated version, the current version recorded, or the current version later withdrawn
- **THEN** the consent state is respectively not valid, not valid, valid and not valid, in the last case because no accepted version remains
