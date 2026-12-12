# frontend-session-auth Specification

## ADDED Requirements

### Requirement: An administrator is asked for the code after the password
When the login answer is a challenge, the sign-in screen SHALL show a field for the one-time code and send it with the challenge to the verify operation; it SHALL NOT treat the challenge as a session, SHALL NOT store it outside memory and SHALL clear it on success, on failure after the limit, on expiry and when the user goes back. The screens, labels and errors SHALL come from the single i18n location. Teachers and students SHALL see no extra step.

#### Scenario: Two steps
- **WHEN** an administrator submits email and password and then the code
- **THEN** the second screen appears after the first, the session starts only after the code is accepted, and the administrator home is shown

#### Scenario: Wrong code
- **WHEN** the code is refused
- **THEN** a generic error is shown, the field is cleared, and no token or profile exists in memory

#### Scenario: Challenge expiry and going back
- **WHEN** the challenge expires or the user chooses to go back
- **THEN** the first screen is shown again, the challenge is discarded and the password is not kept

#### Scenario: No persistence
- **WHEN** the browser storage, cookies and the URL are inspected during and after the two steps
- **THEN** no challenge, code, token or password is found

#### Scenario: Other roles
- **WHEN** a teacher or a student signs in
- **THEN** no code is asked and the flow is the one of today

### Requirement: Signing out revokes the token in the backend
Signing out SHALL call `POST /api/v1/auth/logout` with the current token before clearing the session, and SHALL clear the session even when that call fails or answers 401.

#### Scenario: Sign out revokes
- **WHEN** the user signs out
- **THEN** the backend is called once, the session is cleared and the old token is refused afterwards

#### Scenario: The backend is unreachable
- **WHEN** the call fails
- **THEN** the session is cleared anyway and the login screen is shown
