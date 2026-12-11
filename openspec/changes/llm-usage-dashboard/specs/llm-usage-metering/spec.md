## REMOVED Requirements

### Requirement: The records are readable only by the administrator's command
**Reason**: the dashboard needs the application to read the records, which this requirement forbids.
**Migration**: replaced by "The records are read by the command and, as aggregates, for administrators".

## ADDED Requirements

### Requirement: The records are read by the command and, as aggregates, for administrators
The application role SHALL insert records and read them, without their identifier, only to serve aggregates to an `admin`; it SHALL NOT update or delete them. The command-line role SHALL read and purge them; the worker SHALL have no access. No operation SHALL return individual records.

#### Scenario: The application cannot change records
- **WHEN** the application role updates or deletes a record, or reads its identifier
- **THEN** the database refuses

#### Scenario: Old records are purged
- **WHEN** the purge command runs
- **THEN** records older than the retention are deleted and newer ones remain
