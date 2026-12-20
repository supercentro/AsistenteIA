# functional-demo-environment Specification

## Purpose
Defines an isolated, disposable and reusable demo of the synthetic `[PRUEBA]` scenario with four closed weeks of history, so every teacher and student functionality can be tried at once without touching the persistent database, the operational stack or any credential. Its figures that depend on artificial citation markers are demo data, not a validation of a real model.

## Requirements

### Requirement: The demo is isolated and cannot reach operational resources
The demo SHALL use its own internal network, volume, containers and freshly generated secrets, publish only `127.0.0.1:15173` and `127.0.0.1:18000`, refuse ports 5173, 8000, 5442 and 5434, carry no provider key and no operational credential, and use the substitute model. Its only access to the owner's stack is one dump opened in a read-only session.

#### Scenario: A forbidden or busy port
- **WHEN** the build is started with a forbidden or occupied port
- **THEN** it stops before creating anything

#### Scenario: The source database is not changed
- **WHEN** the build finishes
- **THEN** the source database container is the same, its data are unchanged and no write was made on it

### Requirement: Only synthetic data remain before any service starts
After the data copy and before the API, the worker or the web start, the demo SHALL delete every subject whose name does not start with `[PRUEBA]` and every account outside the 14 synthetic accounts, empty the operator audit and the model-usage metering, and assert the result; any failed assertion aborts the build.

#### Scenario: Foreign data in the copy
- **WHEN** the copy contains an administrator, the owner's accounts or other subjects
- **THEN** they are absent after the purge and the assertions pass only with exactly 2 subjects and 14 accounts

### Requirement: The history covers four closed weeks and respects the application's rules
The spread SHALL place conversations and saved attempts in the four weeks that ended before the last closed Sunday (UTC), computed at build time without changing the system clock, keep every conversation with its messages, keep the attempts of one student on one document in order, place eligibility, accounts, enrolments, subjects, documents and questions before the first week, and be refused when any week of any subject has fewer than 5 distinct students asking.

#### Scenario: Teacher figures
- **WHEN** a teacher reads the activity, topics and signals of a `[PRUEBA]` subject
- **THEN** four weeks with figures appear, older weeks stay suppressed, and topics and signals are not empty

#### Scenario: Student states
- **WHEN** students with different profiles read their history, evolution, progress and recommendations
- **THEN** each sees its own state, including empty ones, and no student sees another's data

### Requirement: Demo data are labelled and are not a validation
The spread SHALL append citation markers to the stored answers of the copy only, because the substitute model writes none and without them topics and signals stay empty; every document of this change that shows a figure derived from them SHALL say that it is demo data and that it does not validate how a real model cites, the quality of answers or the accuracy of the signals.

#### Scenario: A figure that depends on the added markers
- **WHEN** the guide or the report shows topics, signals or the cited-source rate of the demo
- **THEN** it states that they depend on the markers added to the copy and are not a validation of the model

#### Scenario: The persistent data
- **WHEN** the build runs
- **THEN** no marker is added to, and nothing is written on, the persistent database

### Requirement: The demo is reusable and disposable
The script SHALL rebuild the demo from a clean state after `down`, and `down` SHALL remove the containers, network, volume and every demo file; the demo password lives only in a file outside the repository and is never printed or committed.

#### Scenario: Removal
- **WHEN** `down` runs
- **THEN** no object labelled `purpose=eav-demo` and no demo file remains, and `down` reports failure instead of PASS if something is left

#### Scenario: After the change is archived
- **WHEN** the script is run from the archived folder
- **THEN** it finds the repository root with git and refuses to run if `backend/app` is missing

### Requirement: The port relays keep idle connections open
The relays that publish the web and API ports SHALL forward bytes without limiting how long a connection may stay silent: the timeout of the connection to the target applies to connecting only. The page served by the demo SHALL NOT reload by itself while it is used, so a session kept only in the page memory lasts until its token expires, it is closed or the page is reloaded on purpose.

#### Scenario: Watching the demo for longer than the Vite heartbeat
- **WHEN** a page of the demo stays open for 100 seconds, as an anonymous visitor on the login page and signed in with a synthetic teacher or student account while navigating
- **THEN** the document loads once, the Vite WebSocket does not close and the session is not lost

#### Scenario: Correcting the relays of a running demo
- **WHEN** `demo-stack.sh relays` runs
- **THEN** only the two relay containers are recreated; the database, API, worker and web containers keep their identifiers and the data are unchanged
