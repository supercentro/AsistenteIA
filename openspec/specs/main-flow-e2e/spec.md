# main-flow-e2e Specification

## Purpose
Defines the automated end-to-end test of the main flow: from the teacher's upload to the student's answer with its source, against the real stack under the restricted database roles.

## Requirements

### Requirement: The main flow is tested end to end through the interface
The end-to-end test SHALL drive in a browser: the teacher creating a subject, uploading a file and enrolling a student; the worker processing the file; the student accepting the consent and asking a question. It SHALL NOT create the document, its fragments or the enrolment by direct database writes.

#### Scenario: The student gets an answer from the uploaded file
- **WHEN** the file is ready and the enrolled student asks about its content
- **THEN** an answer is shown with a source that names that file and whose snippet contains a random token written only in that file

#### Scenario: The question does not manufacture the source
- **WHEN** the test writes its question
- **THEN** the question contains neither the token nor a citation marker

#### Scenario: A student who is not enrolled is denied
- **WHEN** another student, not enrolled, signs in
- **THEN** the subject is not listed and a question about it is not possible

### Requirement: The end-to-end stack uses the restricted roles and no external model
The API SHALL run with the application role, the worker with the worker role and the teacher SHALL be created with the command-line role. The embedder and the model SHALL be deterministic substitutes; no provider client SHALL be built and no provider key SHALL exist.

#### Scenario: A superuser connection is not accepted
- **WHEN** the end-to-end API starts
- **THEN** it passes the production check that refuses a superuser database role

#### Scenario: A missing grant breaks the run
- **WHEN** the application role cannot read the fragments
- **THEN** the end-to-end test fails

### Requirement: The end-to-end run is disposable and cannot reach other environments
The run SHALL use its own database cluster, ports and generated credentials, SHALL use fictitious data only, SHALL stop its processes when it ends and SHALL fail if a server already listens on its ports.

#### Scenario: A port already taken stops the run
- **WHEN** something already answers on a port of the run
- **THEN** the run fails before any test and nothing is sent to that server
