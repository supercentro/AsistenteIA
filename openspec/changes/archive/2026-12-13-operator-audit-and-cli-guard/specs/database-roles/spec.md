# Spec Delta

## ADDED Requirements

### Requirement: The CLI role changes only administrator accounts and never goes back
The database SHALL refuse any `UPDATE` by the CLI role of a `users` row whose role is not `admin`, any decrease of the token version, and any change of the factor generation other than keeping it, resetting the factor or enrolling the next generation. The refusal SHALL NOT depend on application code, and SHALL NOT affect the application or worker roles. Inserting accounts stays allowed.

#### Scenario: Taking over a student or teacher account is denied
- **WHEN** the CLI role updates the password hash, the disabled state or the token version of a student or a teacher
- **THEN** the statement is refused and the row is unchanged

#### Scenario: Revoked tokens and old secrets cannot be revived
- **WHEN** the CLI role lowers the token version of an administrator or sets an earlier factor generation
- **THEN** the statement is refused and the row is unchanged

#### Scenario: A database with the guards can be adopted again
- **WHEN** an adopted database with the guards is rolled back with `db-adopt --rollback` and adopted again
- **THEN** the adoption succeeds and the migrator owns the guard functions; the guards stay in place during the rollback

#### Scenario: A replica session setting does not switch the guard off
- **WHEN** a session with `session_replication_role = replica` acts as the CLI role
- **THEN** the refused statements are still refused

#### Scenario: Every operator command still works
- **WHEN** each administrative command runs under the CLI role after the guards are installed
- **THEN** it succeeds as before and its persisted state is asserted

## MODIFIED Requirements

### Requirement: The verifier is read-only and compares the catalog with the matrix
The verifier command (`db-verify`) SHALL change nothing, SHALL compare the catalog with the matrix and the rules of this capability, SHALL run a login probe per role with the expected password, and its output MUST NOT contain secrets.

#### Scenario: Clean database
- **WHEN** `db-verify` runs after the bootstrap, the migrations and the grants
- **THEN** it exits 0 and reports each check as passed

#### Scenario: Each kind of drift is detected
- **WHEN** a test introduces a missing or an extra table or column privilege, a grant to `PUBLIC` or to an unknown role, a grant with grant option, a table or type owned by the administrator, a changed role attribute or membership or role-level setting, a changed password, a function, operator, trigger or type in `public` that is neither part of an extension nor a declared guard object, a row-level security object, a database that `PUBLIC` can connect to, or `log_statement` other than `none`
- **THEN** `db-verify` exits non-zero and names the difference

#### Scenario: Column privileges of unexpected grantees are detected
- **WHEN** a privilege on a column (for example `SELECT` on `users.password_hash`) is granted to a role outside the four, or to `PUBLIC`
- **THEN** `db-verify` exits non-zero and names the grantee (`PUBLIC` for the pseudo-role), the table and the column, without any value; it removes no privilege, and a column privilege that the matrix grants to a managed role is not reported
- **Note (2026-11-15, task 19.3, finding P2 of the Codex review of PR #12):** the check of strangers read only the table ACL (`pg_class.relacl`), so column ACLs (`pg_attribute.attacl`) of roles outside the four were not seen. A grant option on a column (TD-043, L-4) and a grant to `PUBLIC` on a whole table remain separate, documented limits and are not part of this scenario

#### Scenario: Run with the least privileges it needs
- **WHEN** `db-verify` runs as the migrator
- **THEN** it reads every catalog it needs and the login probe uses only the passwords of the four roles

#### Scenario: A guard object is altered
- **WHEN** a declared guard function or trigger is missing, disabled, changed in its definition, owner, security mode or search path, or attached to another table, or a table of `public` has a rewrite rule
- **THEN** `db-verify` exits non-zero and names the difference
