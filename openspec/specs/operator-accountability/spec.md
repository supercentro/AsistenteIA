# operator-accountability Specification

## Purpose
Makes the writes performed with the operator commands, or with their database credential, visible afterwards without exposing any sensitive value.

## Requirements

### Requirement: Every writing command and every refusal is logged
Each administrative command that writes, run as a real process with its normal settings, SHALL emit on standard error one log line with the command name, the result and at most the account identifier or a count. A refused command SHALL emit one line with the command name and the refusal result. No line SHALL contain an email, a name, a password, a hash, a secret, a token or a database URL. Standard output SHALL be unchanged.

#### Scenario: A successful command is visible
- **WHEN** an operator disables an administrator with the command run as a process, with no logging configured by the caller
- **THEN** standard error carries one line with `admin-disable`, the account identifier and the success result

#### Scenario: A refused command is visible
- **WHEN** a command names an email that belongs to no administrator
- **THEN** standard error carries one line with the command name and the refusal, without the email and without telling whether another account has it

### Requirement: Writes of the CLI role are recorded by the database
The database SHALL record, in the same transaction so that only committed writes persist, every account insert or update and every usage purge made with the CLI role, by command or by direct statement. A record SHALL hold identifiers, column names and counts, never an old or new value of a secret, name or email.

#### Scenario: A statement outside the commands is recorded
- **WHEN** the CLI role updates an administrator with a direct statement
- **THEN** one record names that account and the changed columns

#### Scenario: A write that does not happen leaves no record
- **WHEN** a write of the CLI role is refused or rolled back
- **THEN** no record is added, and nothing in this capability guarantees a persistent trace of the attempt

#### Scenario: Other roles are not recorded
- **WHEN** the application role updates the consent or the token version of a user
- **THEN** no record is added

#### Scenario: A purge is recorded
- **WHEN** usage records are purged under the CLI role
- **THEN** one record holds the time, the database role, the operation and the number of purged rows

#### Scenario: A created account is recorded
- **WHEN** an account is created with a command
- **THEN** one record holds the time, the database role, the account identifier and its role, and no email, name or hash

### Requirement: The audit is closed to the runtime roles
The application, worker and CLI roles SHALL NOT be able to read, insert, update, delete or truncate the audit, nor to disable or replace what writes it.

#### Scenario: The CLI role tries to hide its trace
- **WHEN** the CLI role attempts to select, insert, update, delete or truncate audit records, or to disable a trigger or replace its function
- **THEN** each attempt is refused and the records are unchanged

### Requirement: Audit records expire
Audit records SHALL be retained for 365 days. A database command run as the migrator SHALL delete only records older than that and SHALL record how many it deleted. No runtime role SHALL be able to run it, and no setting SHALL change the period.

#### Scenario: Only expired records are purged
- **WHEN** the purge runs with records older and newer than 365 days
- **THEN** the older ones are deleted, the newer ones remain and one record holds the number deleted

#### Scenario: A runtime role cannot purge
- **WHEN** the application, worker or CLI role attempts the purge
- **THEN** it is refused and every record remains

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
