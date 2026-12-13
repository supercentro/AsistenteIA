# Spec Delta

## ADDED Requirements

### Requirement: The purge can run unattended
An operator SHALL be able to schedule the purge on the machine that runs the database. Once scheduled, it SHALL run when 7 or more calendar days have passed since the last successful run, SHALL be checked at least daily, and SHALL NOT be active unless the operator registers it explicitly.

#### Scenario: A due purge runs
- **WHEN** the check happens with no recorded success, or 7 or more days after the last one
- **THEN** the purge runs once and the date of the success is recorded

#### Scenario: A purge that is not due does nothing
- **WHEN** the check happens fewer than 7 days after the last success
- **THEN** nothing is started and no connection to the database is made

#### Scenario: Registration is explicit
- **WHEN** the registration script runs without being asked to register
- **THEN** it shows what it would install and changes nothing

### Requirement: The unattended purge touches nothing else
The unattended run SHALL execute only the purge command, in a temporary container. It SHALL NOT start, stop, create or rebuild any other service, and SHALL NOT write credentials, connection strings or the output of failed commands to its files or notifications.

#### Scenario: The database is not running
- **WHEN** the purge is due and the database service is not running and healthy
- **THEN** nothing is started and the attempt is recorded as failed

#### Scenario: The image is missing
- **WHEN** the image of the purge service does not exist on the machine
- **THEN** nothing is built or downloaded and the attempt is recorded as failed

#### Scenario: A failing command leaks nothing
- **WHEN** the purge command fails and prints a connection string
- **THEN** neither the log, the state file nor the notification contains it

### Requirement: A missed or failed purge is visible and retried
A failed attempt SHALL leave the last success unchanged, SHALL end with a non-zero exit code, SHALL be written to the local log, SHALL try to notify the operator, and SHALL be attempted again at the next check. Success SHALL require the command to report both the number of deleted records and a successful result.

#### Scenario: A failure is retried
- **WHEN** an attempt fails and the next check happens
- **THEN** the purge is attempted again

#### Scenario: A zero exit code without the expected report is not a success
- **WHEN** the command ends with code 0 without reporting the deleted count and a successful result
- **THEN** the attempt is recorded as failed

#### Scenario: The operator asks for the state
- **WHEN** the status of the schedule is requested
- **THEN** it reports the last success and whether a purge is overdue, without starting anything

#### Scenario: A command that hangs is stopped
- **WHEN** a step of the run exceeds its time limit, even through a process it started
- **THEN** the run ends, removes its own container or reports that it could not, and records the failure
