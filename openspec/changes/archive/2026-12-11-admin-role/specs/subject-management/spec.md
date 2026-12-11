## MODIFIED Requirements

### Requirement: Listing shows only the caller's subjects
`GET /subjects` SHALL return, for a teacher, only the subjects they teach and, for a student, only the subjects they are enrolled in, ordered by name and then id, as a plain array without pagination. An `admin` SHALL get 403 `FORBIDDEN`.

#### Scenario: Teacher lists their subjects
- **WHEN** a teacher with two subjects lists subjects while another teacher also has subjects
- **THEN** the response contains exactly the caller's two subjects

#### Scenario: Student lists enrolled subjects
- **WHEN** a student enrolled in one of three existing subjects lists subjects
- **THEN** the response contains only that subject

#### Scenario: Empty list
- **WHEN** a user with no subjects lists subjects
- **THEN** the response is 200 with an empty array

#### Scenario: Anonymous client
- **WHEN** a request without a valid token lists subjects
- **THEN** the response is 401

#### Scenario: Administrator
- **WHEN** an administrator lists subjects
- **THEN** the response is 403 `FORBIDDEN`

### Requirement: Subject retrieval hides inaccessible subjects
`GET /subjects/{subject_id}` SHALL return the subject to its owner teacher or to a student enrolled in it, and SHALL answer 404 `NOT_FOUND` with the same body whether the subject does not exist or is not accessible to the caller. A malformed identifier SHALL answer 422. An `admin` SHALL get 403 `FORBIDDEN` for any identifier.

#### Scenario: Owner teacher
- **WHEN** the owning teacher requests their subject
- **THEN** the response is 200 with the subject

#### Scenario: Enrolled student
- **WHEN** an enrolled student requests the subject
- **THEN** the response is 200 with the subject

#### Scenario: Another teacher
- **WHEN** a teacher who does not own the subject requests it
- **THEN** the response is 404 `NOT_FOUND`, identical to the response for a non-existent id

#### Scenario: Student not enrolled
- **WHEN** a student who is not enrolled requests the subject
- **THEN** the response is 404 `NOT_FOUND`, identical to the response for a non-existent id

#### Scenario: Malformed identifier
- **WHEN** the path identifier is not a UUID
- **THEN** the response is 422 `VALIDATION_ERROR`

#### Scenario: Administrator
- **WHEN** an administrator requests an existing or a missing subject
- **THEN** both responses are the same 403 `FORBIDDEN`
