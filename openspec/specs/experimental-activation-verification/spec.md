# experimental-activation-verification Specification

## Purpose
How the twelve optional functionalities are verified together and then activated on the owner's local stack: an isolated stack with substitute providers and synthetic data, the dependency order of the switches, what each functionality must show, the evidence kept, and the gated activation with Gemini.

## Requirements

### Requirement: Verification runs on a disposable, isolated stack
Stage A SHALL run on a stack created for it: its own Compose project name, an internal network, a database on a temporary volume that is destroyed at the end, ports other than 5173, 8000 and 5442, `APP_ENV=test` and role-bound database users as in production.

#### Scenario: refusal on a taken port or a foreign network
- **WHEN** a port of the stack is taken or its network name belongs to another project
- **THEN** the procedure stops before creating anything

#### Scenario: nothing remains after the stage
- **WHEN** stage A finishes
- **THEN** no container, network or volume of the verification exists

### Requirement: Substitute providers and no external call
The stack of stage A SHALL use a substitute LLM and a substitute embedder, no provider key SHALL be present in its environment, and its network SHALL have no route out.

#### Scenario: no external call
- **WHEN** a chat question, a generation of practice questions and a read of the usage dashboard are made
- **THEN** the substitute providers answer, and no request leaves the host

### Requirement: The owner's stack is not touched by stage A
Stage A SHALL NOT read the content of, write to or restart the owner's containers, database, volumes or scheduled purge. Their state SHALL be recorded before and after: container ids and start times, database revision, per-table fingerprints and the value of every switch.

#### Scenario: the persistent stack is untouched
- **WHEN** stage A finishes
- **THEN** the owner's containers have the same ids and start times, the database has the same revision and fingerprints, and every switch has the same value

### Requirement: Synthetic data large enough to pass the minimum groups
The stack SHALL hold only synthetic accounts in a reserved example domain and synthetic material: at least 12 students, 2 teachers (one owning the subject, one not), 1 administrator, 2 subjects, PDF documents with bookmarks and one without bookmarks. Every student that asks or practises SHALL have the consent of the current policy version.

#### Scenario: no real data
- **WHEN** the load finishes
- **THEN** every address is in the reserved domain, no account of the owner's stack is present, and the material contains only synthetic text

### Requirement: Students are approved by the operator and counting starts at the approval
Synthetic students SHALL be approved with the operator command and in no other way. Activity SHALL be produced after each student's approval, because counting starts at the approval (`metrics-student-eligibility`).

#### Scenario: activity before the approval does not count
- **WHEN** a student asks questions before being approved and the aggregates are read
- **THEN** those questions are in no figure, and the same questions asked after the approval are

### Requirement: Switches are exercised in dependency order
Every functionality SHALL be verified switched off and then on, in this order: teacher activity; topics; learning signals; teacher recommendations (browser only, no backend switch); student preferences; practice questions; student practice; practice history; learning progress; adaptive recommendations; usage metering; usage dashboard.

#### Scenario: off means absent
- **WHEN** every switch is off
- **THEN** the routes of the twelve functionalities answer 404 or the interface shows nothing, the deletion routes of preferences and saved practice still work, and chat and material behave as before

### Requirement: Each dependency is proved
For every functionality that needs another one, the verification SHALL switch it on while its prerequisite is off and show the documented refusal, then switch the prerequisite on and show it working.

#### Scenario: a dependent switch without its prerequisite
- **WHEN** the switch of the saved practice is on and the switch of the practice questions is off
- **THEN** the routes of saved practice answer 404 and nothing is stored

#### Scenario: a switch of the browser alone is not a control
- **WHEN** a `VITE_` variable is on and the matching backend switch is off
- **THEN** the backend answers 404 and no data is shown

### Requirement: Aggregates respect their minimum groups
The verification SHALL show, for the activity, the topic ranking and the learning signals, that a figure is withheld below the minimum group and appears at it, and that no figure or field reveals which students are approved.

#### Scenario: figures withheld below the minimum
- **WHEN** four students are approved and active, then a fifth, then one is revoked
- **THEN** the aggregates are withheld with four, appear with five and are withheld again after the revocation

#### Scenario: signals need both sides
- **WHEN** a topic has five students with a signal and four without, then five on each side
- **THEN** the topic is not listed with four on one side and is listed with five on each, with aggregates only: never a student, a question text or a per-student figure

### Requirement: Denied cases are exercised for every functionality
For each of the twelve functionalities the verification SHALL execute the denied cases of its own capability through the API and the real interface: wrong role, a teacher who does not own the subject, a student not enrolled, another student's data, a student without the current consent, an account that is not approved, and a missing or non-administrator account on the dashboard.

#### Scenario: denied cases for each role
- **WHEN** a student calls a teacher route, a teacher of another subject calls the activity of the subject, a student not enrolled asks or practises, a student reads the history of another student, and a teacher calls the administrator dashboard
- **THEN** each call is refused (403 or 404 as its capability specifies) and nothing from the target is in the body or in the logs

#### Scenario: the F8 vector stays closed
- **WHEN** a teacher registers and enrols accounts it controls to pad a group
- **THEN** none of those accounts counts until the operator approves it, and no figure reveals a real student's activity

### Requirement: Practice answers stay in the browser unless saved
The verification SHALL show that a student who practises without saving sends, stores and logs no answer, and that saving is an explicit act that needs the three practice switches and the current consent.

#### Scenario: practice without saving
- **WHEN** a student practises and leaves the page without saving
- **THEN** no request carries the answers, nothing is stored and the figures of the visit are gone

### Requirement: Evidence is kept per functionality
Each stage SHALL write a report in `reports/` of this change: the commands run, the status codes and screens observed, the fingerprints before and after, and one verdict per functionality (PASS, FAIL or PASS WITH GAPS) that names the scenario it refers to. A verdict SHALL NOT rest on a mocked suite alone: each functionality needs a run against a real backend.

#### Scenario: report completeness
- **WHEN** stage A is closed
- **THEN** each of the twelve functionalities has a verdict, a table of the status codes of its routes and a snapshot of its screen

### Requirement: Defects are reported, not silently fixed
A behaviour that contradicts the spec of its capability SHALL be recorded with its severity and traced to that capability. It SHALL NOT be fixed inside this change but through `/opsx:update` or a new change, and the change SHALL NOT be archived with an open blocker or major finding. Residual risks go to `docs/technical-debt.md` and lessons to `docs/lessons-learned.md`.

#### Scenario: a defect is found
- **WHEN** an observed behaviour contradicts the spec of its capability
- **THEN** the report names the capability, the scenario, the severity and the evidence, and no application code is edited in this change

### Requirement: Activation on the owner's stack needs explicit authorisation per step
Stage B SHALL NOT start, and none of its steps SHALL run, without the owner's explicit authorisation of that step: the backup, the synthetic accounts, the administrator, the approvals and each switch.

#### Scenario: the owner has not authorised a step
- **WHEN** a step of stage B has no explicit authorisation in the conversation
- **THEN** it is not executed and the report says it was not authorised

### Requirement: Activation changes only the environment of two containers
Stage B SHALL use an override file kept outside the repository and recreate only the API and frontend containers with `--no-deps --no-build`. It SHALL NOT edit any `.env` file, run `docker compose start` or `up`, restart the database container or touch the scheduled purge.

#### Scenario: the database container is not restarted
- **WHEN** a switch is turned on
- **THEN** the database container keeps its id and start time, and the scheduled purge keeps its configuration

### Requirement: A verified backup precedes the first write
A backup with checksums in two folders SHALL exist and be verified before the first write of stage B, and the state (switch values, revision, counts) SHALL be recorded before, after each switch and at the end.

#### Scenario: no backup, no write
- **WHEN** the backup is missing or its checksums do not match
- **THEN** no account is created and no switch is turned on

### Requirement: Gemini stays the provider under a budget
In stage B the usage metering and a budget limit SHALL be on before the first call to Gemini, and only fragments of synthetic material SHALL be sent.

#### Scenario: the budget is set first
- **WHEN** the first switch that calls Gemini is requested
- **THEN** the metering is on and the limits are configured, and otherwise the switch is not turned on

### Requirement: Activation is reversible and one switch at a time
The rollback SHALL be one command that recreates the two containers without the override, and SHALL be rehearsed on the disposable stack first. A switch SHALL be turned on only after the smoke check of the previous one passed.

#### Scenario: activation is reversible
- **WHEN** the rollback command is run after the switches were on
- **THEN** every switch is off again, the revision and the fingerprints of the data are unchanged, and the synthetic rows remain until the owner asks for their removal

#### Scenario: one switch at a time
- **WHEN** a switch is turned on and its smoke check of routes and screen fails
- **THEN** that switch is turned off again before anything else is changed

### Requirement: Only listed synthetic accounts are used on the owner's stack
On the persistent database the operator SHALL approve only the synthetic students listed in the owner's authorisation. An account outside the reserved synthetic domain SHALL NOT be approved, enrolled or used for verification unless the owner names it. Real students remain excluded (R-D10, TD-003, TD-072 and the legal evaluation).

#### Scenario: an account outside the list
- **WHEN** an approval is requested for an address that is not in the authorised list
- **THEN** it is refused before the command is run

### Requirement: The reach of the global switches is stated
Because the switches are global, the report SHALL list the subjects and accounts that exist on the owner's stack and say that the owner's own accounts can see the functionalities while they are on.

#### Scenario: the reach is listed
- **WHEN** the first switch of stage B is turned on
- **THEN** the report lists the subjects and the count of accounts by role and domain, with no address outside the reserved domain written in it

### Requirement: The policy wording gates the dependent functionalities
The functionalities that depend on the privacy-policy version `2026-12-v3` (saved practice, progress and adaptive recommendations) SHALL NOT be switched on in stage B until the owner has approved its wording.

#### Scenario: the wording is pending
- **WHEN** the owner has not approved the wording of `2026-12-v3`
- **THEN** those three functionalities stay off in stage B

### Requirement: No secret in the evidence and no stray state
Secrets, passwords, tokens and credentials of the synthetic accounts SHALL NOT be written in the repository, in the reports or in any log; they stay in a file outside the repository. At the end of each stage the report SHALL state the value of every switch, what remains running, the synthetic rows that remain and how to remove them.

#### Scenario: no secret in the evidence
- **WHEN** the reports and logs of the change are scanned
- **THEN** no password, token, key, hash or address outside the reserved synthetic domain is found

#### Scenario: the owner's stack is closed
- **WHEN** stage A is closed
- **THEN** the owner's stack still has every switch off
