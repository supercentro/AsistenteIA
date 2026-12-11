# frontend-account-privacy Specification

## Purpose
Gives a signed-in student or teacher one place to withdraw consent or delete their data, saying before each action what it removes and what it does not. Delivered in two Pull Requests (#43 and #44): the scenarios marked (deletion) were the second step.

## Requirements

### Requirement: An account page for students and teachers
The interface SHALL offer an account page to students and teachers, also to a student held at the consent screen, who SHALL find a link to it there. It SHALL give a held student no access to subjects, conversation content or chat. An `admin` SHALL get the "not allowed" view instead of the page; this limits the interface, not the operations of the API on its own account.

#### Scenario: Held student
- **WHEN** a student without valid consent opens the account page from the consent screen
- **THEN** the page is shown and every other student route still leads to the consent screen

#### Scenario: Signed out
- **WHEN** someone without a session opens the page
- **THEN** they are sent to sign in and no request is made

#### Scenario: Administrator
- **WHEN** an administrator opens the page
- **THEN** the "not allowed" view is shown and the account page is not rendered

### Requirement: What the page offers follows the stored profile
The account page SHALL read `GET /users/me` when it opens and decide what to offer from that answer, not from the session copy, which a 403 `CONSENT_REQUIRED` empties. That read SHALL NOT release or hold the student by itself: the gate keeps holding a student whose session version is not the current one. A withdrawal time SHALL only choose the wording shown while there is no accepted version; it SHALL NOT hold a student whose version is current.

#### Scenario: The policy changed during the session
- **WHEN** a student holding an earlier accepted version is held after a 403 `CONSENT_REQUIRED` and opens the account page
- **THEN** the withdrawal is offered

#### Scenario: Accepting again from a session that did not see the withdrawal
- **WHEN** the stored profile says withdrawn, the session copy still has the current version, and the person follows the link to accept again
- **THEN** they reach the consent screen, held as the server holds them

#### Scenario: A successful withdrawal
- **WHEN** the withdrawal is answered 200 in the session that asked for it
- **THEN** that response replaces the session profile, so the student is held, and the page's stored profile, so the withdrawal is no longer offered

#### Scenario: The profile cannot be read
- **WHEN** reading the profile fails
- **THEN** the page shows an error with retry for the consent section, offers no withdrawal and the student stays held

#### Scenario: The server holds a version the interface does not know
- **WHEN** the stored version equals the interface's current one although the chat answered `CONSENT_REQUIRED`
- **THEN** the student stays held and no repeated requests are made

#### Scenario: A stale withdrawal time
- **WHEN** the profile has the current accepted version and also a withdrawal time
- **THEN** the student is not held and the page offers the withdrawal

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

### Requirement: Failures never claim success
The page SHALL show an error with retry when an action fails, and SHALL say the outcome is unknown when the service was unavailable while storing it.

#### Scenario: Server error
- **WHEN** an action is answered 500
- **THEN** an error is shown and the data is not reported as removed

#### Scenario: Outcome unknown
- **WHEN** an action is answered 503 or gets no answer in time
- **THEN** the page says it could not confirm the result and how to check it

### Requirement: The account page is accessible
The page SHALL take its texts from the Spanish copy module, work by keyboard and at 320 pixels, and an accessibility scan SHALL report no serious or critical violation. It SHALL write nothing to browser storage, and SHALL keep the typed password only until the request is sent or the confirmation is closed.

#### Scenario: Keyboard and narrow screen
- **WHEN** the page is used by keyboard at 320 pixels
- **THEN** every action and confirmation can be completed without horizontal scrolling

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
