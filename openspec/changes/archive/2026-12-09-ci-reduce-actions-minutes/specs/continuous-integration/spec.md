## MODIFIED Requirements

### Requirement: CI runs quality gates on push and pull request
A GitHub Actions workflow SHALL run on every Pull Request and on every push to the `main` branch, once per commit of a Pull Request, and execute backend lint, format check, `mypy --strict`, unit tests and integration tests against a PostgreSQL 15 + pgvector service, plus frontend lint, format check, type check, unit tests and build. A newer commit of the same Pull Request SHALL cancel the run still in progress for the older one, and a run for `main` SHALL never be cancelled.

#### Scenario: All gates green
- **WHEN** a change that satisfies every gate is pushed
- **THEN** every CI job completes successfully

#### Scenario: A gate fails
- **WHEN** any lint, type, test or build step fails
- **THEN** the workflow is marked failed and the failing step is identifiable

#### Scenario: One run per commit of a pull request
- **WHEN** a commit is pushed to a branch that has an open Pull Request
- **THEN** exactly one workflow run starts for it, with the event `pull_request`

#### Scenario: A merge to main is validated
- **WHEN** a Pull Request is merged into `main`
- **THEN** a run for the push to `main` executes the same jobs and is not cancelled by a later push

#### Scenario: An obsolete run is cancelled
- **WHEN** a second commit is pushed to the same Pull Request while the run of the first is in progress
- **THEN** the run of the first commit is cancelled and the run of the second completes

### Requirement: Database privilege tests are a mandatory gate
CI SHALL run, on every Pull Request and on every push to `main`, the bootstrap, the migrations with grants, `db-verify`, the positive and negative privilege tests and the role-bound integration suite against the database service container, and a failing or missing prerequisite (for example the administrator URL) MUST fail the job, never skip the tests. The role-bound suite SHALL use a dedicated `*_test` database and reserved role names, and SHALL NOT call external services.

#### Scenario: Gate runs and passes
- **WHEN** a pull request changes backend code
- **THEN** the privilege job runs after the bootstrap and the migrations and reports the number of privilege tests executed

#### Scenario: Missing prerequisite fails the job
- **WHEN** the administrator URL needed to create the test roles is absent
- **THEN** the job fails with a message naming the missing variable instead of skipping

#### Scenario: A new table without decision fails CI
- **WHEN** a pull request adds a table without a matrix decision
- **THEN** the privilege job fails and names the table
