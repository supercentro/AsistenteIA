## ADDED Requirements

### Requirement: Administrators are created only by an administrative command
The role `admin` SHALL be given only by `python -m app.cli create-admin`, with the input rules of `create-teacher`. No HTTP operation SHALL create or promote one, the application database role SHALL NOT be able to write the role, and `seed` SHALL NOT create one.

#### Scenario: Successful creation
- **WHEN** the command runs with a new email and a valid password
- **THEN** an `admin` account exists, the exit code is 0 and the output contains neither password nor hash

#### Scenario: Registration cannot create an administrator
- **WHEN** a registration request carries `"role": "admin"`
- **THEN** the created account has role `student`

#### Scenario: Existing email
- **WHEN** the email already has an account of any role
- **THEN** nothing changes and the exit code is non-zero

#### Scenario: The application role tries to write the role
- **WHEN** the application database role inserts or updates `users.role`
- **THEN** the database refuses

### Requirement: An administrator reaches no course data
An authenticated `admin` SHALL get 403 `FORBIDDEN` on every operation about subjects, documents, topics, enrollments, conversations, chat, preferences or activity. It SHALL be admitted only to the operations on its own account and to those declared for `admin`.

#### Scenario: Course operations
- **WHEN** an administrator calls any such operation, with an existing or a missing identifier
- **THEN** the response is 403 and nothing is read, changed or sent to the model

#### Scenario: A route without classification
- **WHEN** a route is added to the API without declaring the roles it admits
- **THEN** the test suite fails

#### Scenario: An administrator cannot be enrolled
- **WHEN** a teacher enrolls the email of an administrator
- **THEN** the answer is the same as for an email that cannot be enrolled and no enrollment exists

#### Scenario: The role is read from the database
- **WHEN** a token carries a `role` claim `admin` and the stored role is another
- **THEN** the stored role is applied
