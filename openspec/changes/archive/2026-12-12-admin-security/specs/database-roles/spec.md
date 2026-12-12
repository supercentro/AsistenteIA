# database-roles Specification

## ADDED Requirements

### Requirement: Account-security columns have their own minimal grants
The privilege matrix SHALL grant the account-security columns of `users` (token version, disabled state, factor generation, last accepted step, failure counter, lock time) to the application and CLI roles only, each with `UPDATE` on just the columns it needs and none on `role`, `email` or, for the application role, `password_hash`. The worker role SHALL have nothing on `users`. The grants SHALL be applied with the migration and checked by `db-verify`.

#### Scenario: The application role cannot write what it must not
- **WHEN** the application role updates `users.role`, `users.email`, `users.password_hash`, the disabled state or the factor generation
- **THEN** the database refuses (SQLSTATE 42501)

#### Scenario: The application role writes only its columns
- **WHEN** the application role updates the token version, the last accepted step, the failure counter or the lock time of an account
- **THEN** the statement succeeds, and it cannot read or write any other table it had no access to before

#### Scenario: The CLI role
- **WHEN** the CLI role updates `password_hash`, the token version, the disabled state, the factor generation, the failure counter or the lock time
- **THEN** the statements succeed, and an update of `role` or `email` is refused

#### Scenario: The worker role
- **WHEN** the worker role reads or writes `users`
- **THEN** the database refuses

#### Scenario: Verification
- **WHEN** `db-verify` runs on a database migrated to this change
- **THEN** it reports no findings, and it reports a finding when any of those grants is added or removed by hand

#### Scenario: Rollback
- **WHEN** the migration is downgraded
- **THEN** the columns and their grants are removed, and rows of the earlier model are unchanged
