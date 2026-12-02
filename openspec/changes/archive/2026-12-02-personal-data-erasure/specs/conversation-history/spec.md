# Spec Delta

## REMOVED Requirements

### Requirement: Conversation tables follow the least-privilege model
**Reason**: it required the command-line role to read and delete conversations for a command that does not exist (TD-058).
**Migration**: replaced by "Conversation tables are open to the API only, with the declared privileges"; applying the privilege matrix removes the grants.

## ADDED Requirements

### Requirement: Conversation tables are open to the API only, with the declared privileges

The three new tables (`conversations`, `messages`, `message_sources`) SHALL be created by the migrator role, closed by default to all runtime roles, and granted exactly the privileges of the privilege matrix (`app/db_privileges.py`, `docs/data-model.md`, verified by `db-verify`). No role SHALL be granted UPDATE.

#### Scenario: App role can read and insert
- **WHEN** the API process (asistente_app) operates on conversation tables
- **THEN** SELECT and INSERT (only the columns the code sets) succeed on all three tables and DELETE succeeds on `conversations` only

#### Scenario: Deleting a conversation removes its messages and sources
- **WHEN** the API process deletes a conversation
- **THEN** its messages and message_sources are removed by `ON DELETE CASCADE` without a DELETE grant on them, and `message_sources.chunk_id` is set to NULL when a chunk is deleted

#### Scenario: App role cannot update or delete children directly
- **WHEN** the API process attempts an UPDATE on a conversation table, or a DELETE on `messages` or `message_sources`
- **THEN** the database denies it

#### Scenario: Worker role has no access
- **WHEN** the worker process (asistente_worker) attempts any operation on conversation tables
- **THEN** the database denies it

#### Scenario: CLI role has no access
- **WHEN** the CLI process (asistente_cli) attempts any operation on conversation tables
- **THEN** the database denies it
