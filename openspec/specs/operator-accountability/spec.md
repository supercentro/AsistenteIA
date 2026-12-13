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
