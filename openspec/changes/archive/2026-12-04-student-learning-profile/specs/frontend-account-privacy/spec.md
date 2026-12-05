# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: The three actions are distinct and explained`
- TO: `### Requirement: The actions are distinct and explained`

## MODIFIED Requirements

### Requirement: The actions are distinct and explained
The page SHALL present deleting conversations (students), withdrawing consent (when consent is recorded), deleting the account and deleting explanation preferences (students) as separate actions, each with its own confirmation that states what is removed and what is kept. The account deletion text SHALL say that it cannot be undone and that backups and technical records are not erased by it, and its confirmation SHALL ask for the current password.

#### Scenario: Cancel
- **WHEN** the person cancels a confirmation
- **THEN** no request is made

#### Scenario: Preferences deletion with the interface switch off (decision Q11)
- **WHEN** a student opens the page, whether the interface switch is on or off
- **THEN** the deletion of explanation preferences is offered as a separate action with its own confirmation

#### Scenario: Withdraw
- **WHEN** a student confirms the withdrawal
- **THEN** the page says that nothing was deleted and that the chat is unavailable until they accept again

#### Scenario: Delete account (deletion)
- **WHEN** the deletion succeeds
- **THEN** the session and every cached response are cleared, the sign-in screen says the account was deleted, and the next sign-in is not sent back to the account page

#### Scenario: Late answer after another sign-in
- **WHEN** the answer to a deletion or withdrawal arrives after another session has started
- **THEN** the new session is not ended or changed

#### Scenario: Consent screen after withdrawing
- **WHEN** a student who withdrew reaches the consent screen, also from another tab whose session did not see the withdrawal
- **THEN** it reads the stored profile for its wording and does not claim that the policy changed; if that read fails, its wording claims neither

#### Scenario: When withdrawal is offered
- **WHEN** the profile holds an accepted version, even if the policy version changed since
- **THEN** the withdrawal is offered

#### Scenario: Wrong password (deletion)
- **WHEN** the deletion is answered 403 `PASSWORD_CONFIRMATION_FAILED`
- **THEN** the page says the password is not correct, nothing is reported as deleted and the session is kept

#### Scenario: Too many attempts (deletion)
- **WHEN** the deletion is answered 429
- **THEN** the page asks to wait before trying again and the session is kept

#### Scenario: Teacher with subjects (deletion)
- **WHEN** the deletion is answered 409
- **THEN** the page says the account still has subjects, that deleting a subject also deletes its material and its students' conversations, and whom to ask; the session is kept

## ADDED Requirements

### Requirement: The account page offers to delete all explanation preferences
The account page SHALL offer a student a separate action to delete the explanation preferences of every subject, with its own confirmation saying that it removes the choices of all subjects, that nothing else is deleted and that the assistant explains as before afterwards. It SHALL be available also to a student held at the consent screen. It SHALL be offered whether the interface switch `VITE_STUDENT_PREFERENCES_ENABLED` is on or off (decision Q11).

#### Scenario: Delete all
- **WHEN** the student confirms
- **THEN** one request is sent, the page says the preferences were deleted and nothing else changed

#### Scenario: Held student
- **WHEN** a student without current consent opens the account page
- **THEN** the action is offered

#### Scenario: Interface switch off
- **WHEN** the interface switch is off and a student opens the account page
- **THEN** the action is offered and works, and no request is made to read or replace preferences; the reason is that the backend deletion works with its own switch off and a student must always be able to remove what may have been stored (approved on 2026-12-03), while the panel to read or edit the choices exists only with the switch on

#### Scenario: Teacher
- **WHEN** the user is a teacher
- **THEN** the action is not shown

#### Scenario: Failure
- **WHEN** the request is answered 500, 503 or gets no answer
- **THEN** the page does not claim success and, for 503 or no answer, says the result could not be confirmed
