# Spec Delta

## MODIFIED Requirements

### Requirement: The ORM inserts only the columns the code sets
The model SHALL mark columns that the code never sets on insert (`ingestion_jobs.locked_by` and `locked_until`, `documents.error_message` and `error_code`, `users.consent_version`, `consent_accepted_at`, `consent_withdrawn_at` and `consent_withdrawn_version`) as fetched server values, so the `INSERT` the ORM emits omits them and the matrix grants `INSERT` only on the columns the code sets. A mapper whose application role cannot read a column MUST NOT request it through `RETURNING`.

#### Scenario: The emitted INSERT omits the unset columns
- **WHEN** the application creates a job, a document or a user, one object or several in one flush
- **THEN** the captured `INSERT` lists only the columns the code sets and neither it nor its `RETURNING` names the eight columns

#### Scenario: The minimum privilege is enough
- **WHEN** the application role, without `INSERT` on the eight columns and without `SELECT` on `ingestion_jobs.locked_by` and `locked_until`, uploads a document and registers a user
- **THEN** both succeed and the persisted rows have those columns `NULL`

#### Scenario: A forged value is refused
- **WHEN** a session of the application role inserts a value into one of the eight columns
- **THEN** PostgreSQL refuses with insufficient privilege
