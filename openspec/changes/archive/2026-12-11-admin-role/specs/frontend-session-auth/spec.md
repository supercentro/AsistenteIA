## MODIFIED Requirements

### Requirement: Users sign in with email and password
The interface SHALL provide a login screen that sends the credentials to `POST /auth/login`, then loads the profile with `GET /users/me`, and only then treat the user as signed in and send them to the home of their role: the subject list for teachers and students, the administrator home for an `admin`. Every role uses this screen.

#### Scenario: Student signs in
- **WHEN** a registered student submits valid credentials
- **THEN** the interface calls login, then `GET /users/me`, shows the subject list and the navigation of a student

#### Scenario: Teacher signs in
- **WHEN** a teacher created by the administrative command submits valid credentials
- **THEN** the interface shows the subject list and the navigation of a teacher

#### Scenario: Administrator signs in
- **WHEN** an administrator created by the administrative command submits valid credentials
- **THEN** the interface shows the administrator home with sign-out and requests no course data

#### Scenario: Wrong credentials
- **WHEN** the API answers 401 `INVALID_CREDENTIALS`
- **THEN** the screen stays on the login form, shows one Spanish message that does not say whether the email or the password was wrong, keeps no token and does not redirect

#### Scenario: Profile cannot be loaded after a successful login
- **WHEN** login succeeds but `GET /users/me` fails
- **THEN** no session is established, the token is discarded and the user sees a generic Spanish error

#### Scenario: Required fields are validated before sending
- **WHEN** the email or the password is empty, the email is longer than 255 characters, the email contains non-ASCII characters, or the password is longer than 128 characters
- **THEN** no request is sent and the invalid fields show a Spanish error

#### Scenario: Submitting twice is prevented
- **WHEN** the form is submitted while a login request is in flight
- **THEN** the submit control is disabled and only one request is sent

#### Scenario: Too many attempts
- **WHEN** the API answers 429 and the browser can read a valid `Retry-After` header
- **THEN** the screen shows a Spanish message with the number of seconds to wait, without exposing any server text

#### Scenario: Too many attempts when the wait time is not readable
- **WHEN** the API answers 429 and `Retry-After` is missing, invalid or not exposed to the browser by the server's cross-origin configuration (TD-021)
- **THEN** the screen shows the generic Spanish rate-limit message without a number

#### Scenario: Server unavailable
- **WHEN** the API answers 503 or cannot be reached
- **THEN** the screen shows a Spanish message that the service is unavailable and allows trying again

### Requirement: The role comes from the backend
The signed-in user and role SHALL be taken from `GET /users/me` and never from the contents of the token, which the interface does not decode. The consent fields of the profile SHALL be kept with the profile and SHALL NOT be interpreted, displayed or enforced by this change.

#### Scenario: Role from the profile
- **WHEN** the profile answers `role: student`, `role: teacher` or `role: admin`
- **THEN** the navigation and the guarded routes follow that value

#### Scenario: Token claims are ignored
- **WHEN** a token contains a different role claim than the profile
- **THEN** the interface behaves according to the profile

### Requirement: Routes are protected by authentication and role
Protected routes SHALL render only for a signed-in user, and role-restricted routes SHALL render only for the allowed roles. The default home SHALL depend on the role: the administrator home for an `admin`, the subject list otherwise. This is a usability layer: the backend stays the authority and answers 401 and 403 independently.

#### Scenario: Anonymous visitor
- **WHEN** an anonymous visitor opens a protected route
- **THEN** the login screen is shown and no protected data is requested

#### Scenario: Return to the requested page
- **WHEN** a visitor was redirected to login from an internal route and signs in
- **THEN** the interface returns to that route

#### Scenario: No return to the previous user's page after sign-out
- **WHEN** a user signs out deliberately
- **THEN** the login screen does not remember the page they were on, so the next person to sign in lands on the default home

#### Scenario: Unsafe return target
- **WHEN** the stored return target is an absolute URL, a protocol-relative URL (`//host`), or resolves to the login or registration routes (also through a different letter case, dot segments, a trailing slash or percent-encoding)
- **THEN** it is ignored and the user goes to the default home

#### Scenario: Wrong role
- **WHEN** a signed-in user opens a route reserved for another role
- **THEN** a Spanish "not allowed" view is shown, the restricted content is not rendered and its data is not requested

#### Scenario: Signed-in user opens the authentication screens
- **WHEN** a signed-in user opens the login or registration route
- **THEN** the interface redirects to the default home
