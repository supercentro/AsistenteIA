# Development Guide

How to set up the environment, run the stack and run quality checks for AsistenteIA.

> Status: the scaffold (`project-scaffold`), authentication (`auth-and-roles`: users, JWT, roles, consent, admin CLI), subjects and enrollments, the documents schema and document ingestion (`document-ingestion`: upload API and background worker), and the RAG chat endpoint (`chat-rag-endpoint`: POST /chat, conversations, Gemini LLM, embedder at startup) are implemented. Items marked _(planned)_ arrive with later OpenSpec changes. When a command changes, update this guide in the same change.

## Prerequisites

- Docker and Docker Compose (primary, evaluated way to run the stack)
- Git
- For running tools outside Docker: `uv` (provisions Python 3.12) and Node.js LTS (>= 20.19) with npm

## 1. Clone and configure

```bash
git clone https://github.com/supercentro/AsistenteIA.git
cd AsistenteIA
cp backend/.env.example backend/.env
cp backend/.env.worker.example backend/.env.worker
cp backend/.env.db.example backend/.env.db
cp frontend/.env.example frontend/.env
```

**Environment files of the database roles** (change `database-least-privilege`). Besides `backend/.env`, `backend/.env.worker` and `backend/.env.db`, the least-privilege design uses `backend/.env.migrate` (`MIGRATION_DATABASE_URL`, the migrator role; read by Alembic, `db-migrate`, `db-grants` and `db-verify`), `backend/.env.roles` (the administrator URL and the four working-role passwords; read only by the role bootstrap and by `db-verify`), `backend/.env.cli` (`CLI_DATABASE_URL`; read by the administrative commands) and `backend/.env.test` (`TEST_DATABASE_URL`, `TEST_ADMIN_DATABASE_URL`; host-only, read by pytest, never by a container). A new checkout creates each one from its `*.example` file. On the development machine of the project they have existed since 2026-11-14 (stage S21 of the real run): `backend/.env` and `backend/.env.worker` name the restricted roles and hold no `POSTGRES_*` or test variable. A `TEST_DATABASE_URL` left in `backend/.env` is still honoured by the tests, with `.env.test` taking precedence.

Each Compose service reads **only its own file**, so a process never receives a variable it does not use: `backend/.env` (API), `backend/.env.worker` (ingestion worker, no `JWT_SECRET`, no CORS or HTTP setting) and `backend/.env.db` (PostgreSQL, only `POSTGRES_*`). The example files document every variable with **placeholder** values. Replace every `CHANGE_ME` locally and never commit the real files (`.env`, `.env.worker`, `.env.db` are git-ignored; the `*.example` files are tracked):

```bash
python -c "import secrets; print(secrets.token_hex(16))"   # e.g. for POSTGRES_PASSWORD (the database ADMINISTRATOR: .env.db and ADMIN_DATABASE_URL of .env.roles; the API and the worker use their own role passwords, see below)
```

Backend variables. The column **File** says where each one lives: `API` = `backend/.env`, `worker` = `backend/.env.worker`, `both` = `DATABASE_URL`, `APP_ENV`, `LOG_LEVEL`, `DB_CONNECT_TIMEOUT_SECONDS` and `DB_IDLE_IN_TRANSACTION_TIMEOUT_SECONDS` in each of the two files, `db` = `backend/.env.db`. A variable placed in the wrong file is ignored: neither process rejects settings it does not read, so a tuning put in `backend/.env` that belongs to the worker has no effect.

| Variable | File | Purpose | Default |
|---|---|---|---|
| `DATABASE_URL` | both | Application database (`postgresql+psycopg://...`). Host `db` inside compose, `127.0.0.1:5442` from the host. The user is the restricted role of each service (`asistente_app` in `.env`, `asistente_worker` in `.env.worker`), never the administrator: the API and the worker **refuse to start as a PostgreSQL superuser** (they ask the server; the test-only `ALLOW_SUPERUSER_DATABASE_ROLE` is rejected unless `APP_ENV=test`) | required |
| `APP_ENV` | both | `development`, `test` or `production` | `development` |
| `CORS_ORIGINS` | API | Comma-separated allowed origins. `*` is rejected. Mandatory and explicit when `APP_ENV=production` | `http://localhost:5173` (development only) |
| `LOG_LEVEL` | both | Python log level | `INFO` |
| `DB_CONNECT_TIMEOUT_SECONDS` | both | Seconds allowed to open a PostgreSQL connection (1-60); keeps `/health` from hanging | `5` |
| `JWT_SECRET` | API | HS256 signing key. **Required in every environment**, at least 32 bytes; values containing `CHANGE_ME`/`changeme` or with fewer than 8 distinct characters are rejected. Generate: `python -c "import secrets; print(secrets.token_urlsafe(48))"` | required |
| `JWT_ISSUER`, `JWT_AUDIENCE` | API | `iss` and `aud` claims, both validated on every request | `asistenteia`, `asistenteia-api` |
| `JWT_EXPIRE_MINUTES` | API | Access-token lifetime (1-1440) | `60` |
| `PRIVACY_POLICY_VERSION` | API | Current privacy-policy version (1-20 chars) that users must accept. Mirror any override in `frontend/src/lib/privacyPolicy.ts` | `2026-12-v3` |
| `LOGIN_RATE_LIMIT` | API | Login attempts per client address, `<n>/<second\|minute\|hour>` | `10/minute` |
| `REGISTER_RATE_LIMIT` | API | Registrations per client address (independent counters, same format) | `5/minute` |
| `MAX_UPLOAD_MB` | API | Size limit of one upload | `10` |
| `MAX_PDF_PAGES`, `MAX_EXTRACTED_CHARS`, `MAX_CHUNKS_PER_DOCUMENT` | worker | Page, extracted-text and chunk limits of one document | `300`, `2000000`, `2000` |
| `MAX_DOCUMENTS_PER_SUBJECT` | API | Documents of one subject in any status; the next upload gets `409` | `50` |
| `INGESTION_QUEUE_MAX`, `INGESTION_PENDING_BYTES_MAX_MB`, `UPLOAD_MAX_IN_FLIGHT` | API | Unfinished jobs, bytes waiting for the worker and uploads being received at once; above them uploads get `503` | `100`, `200`, `4` |
| `UPLOAD_RATE_LIMIT` | API | Uploads per client address (in memory, same limits as the login limiter) | `10/minute` |
| `UPLOAD_BODY_TIMEOUT_SECONDS`, `UPLOAD_BODY_IDLE_SECONDS` | API | Total deadline for the upload body and longest silence inside it (`408`) | `120`, `20` |
| `INGESTION_MAX_ATTEMPTS`, `INGESTION_LEASE_SECONDS`, `INGESTION_JOB_DEADLINE_SECONDS`, `INGESTION_JOB_MAX_AGE_HOURS`, `INGESTION_BATCH_SIZE` | worker | Worker: attempts per job, lease, deadline per attempt (must be greater than the lease), age after which an unprocessed job expires, embedding batch | `3`, `120`, `600`, `24`, `16` |
| `PDF_CHILD_MAX_MEMORY_MB`, `PDF_CHILD_CPU_SECONDS`, `PDF_CHILD_TIMEOUT_SECONDS`, `PDF_CHILD_MAX_OUTPUT_MB` | worker | Limits of the isolated PDF process | `768`, `20`, `30`, `8` |
| `DB_STATEMENT_TIMEOUT_API_SECONDS` | API | PostgreSQL `statement_timeout` of the API | `15` |
| `DB_STATEMENT_TIMEOUT_WORKER_SECONDS` | worker | PostgreSQL `statement_timeout` of the worker | `60` |
| `DB_IDLE_IN_TRANSACTION_TIMEOUT_SECONDS` | both | `idle_in_transaction_session_timeout` of each engine | `30` |
| `EMBEDDER_BACKEND`, `ALLOW_FAKE_EMBEDDER` | both | `local` (real model) or `fake` (deterministic vectors). `fake` is accepted only with `APP_ENV=test`, or with `ALLOW_FAKE_EMBEDDER=true` outside production. The API loads the embedder at startup for RAG queries; the worker loads it for document ingestion | `local`, `false` |
| `EMBEDDING_MODEL_PATH` | both | Directory of the model inside the API and worker images | `/opt/models/paraphrase-multilingual-MiniLM-L12-v2` |
| `EMBEDDING_THREADS` | worker | Threads used for inference (1-256). Commented out in `.env.worker.example`: unset means the effective CPU quota of the container (cgroup), so a 4-CPU limit gives 4 threads | unset |
| `SEED_TEACHER_EMAIL`, `SEED_TEACHER_PASSWORD`, `SEED_STUDENT_EMAIL`, `SEED_STUDENT_PASSWORD` | CLI | Read only by `python -m app.cli seed` (environment, `backend/.env.cli` or `backend/.env`); no defaults exist | optional |
| `CLI_DATABASE_URL` | CLI (`.env.cli`) | URL of the CLI database role used by `create-teacher`, `create-admin` and `seed`; deliberately not `DATABASE_URL` | required for the commands |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | db | Read by the `db` compose service | required for compose |
| `TEST_DATABASE_URL` | `.env.test` (host only) | **Integration tests only**; never read by the application and not part of `backend/.env.example` any more. A legacy value in `backend/.env` is still honoured | required for integration tests |
| `TEST_ADMIN_DATABASE_URL` | `.env.test` (host only) | Administrator URL of the role-bound tests (same server as `TEST_DATABASE_URL`); they fail, not skip, when it is missing | required for role-bound tests |
| `MIGRATION_DATABASE_URL` | `.env.migrate` | URL of the migrator role, read by `alembic/env.py` through `MigrationSettings`; **never falls back to `DATABASE_URL`** and needs no `JWT_SECRET` | required to run Alembic |
| `ADMIN_DATABASE_URL`, `DB_MIGRATOR_PASSWORD`, `DB_APP_PASSWORD`, `DB_WORKER_PASSWORD`, `DB_CLI_PASSWORD` | `.env.roles` | Read only by the role bootstrap (`RolesSettings`): administrator URL and the four working-role passwords (at least 16 characters, all different, no placeholder) | required for the bootstrap and `db-verify` |

Frontend (`frontend/.env`): `VITE_API_URL=http://localhost:8000/api/v1`, and optionally `VITE_TEACHER_ACTIVITY_ENABLED=false` (the default; the teacher activity page needs `true` here **and** `TEACHER_ACTIVITY_ENABLED=true` in the backend, which a real installation must not set before TD-069 is closed). The Playwright dev server of `playwright.config.ts` sets it to `true` for the mocked suite only; a dev server that is already running without it shows no link, so run the mocked spec of the activity page against a server started with the flag.

The topic views (change `frequent-questions-and-topics`) need `VITE_TEACHER_TOPICS_ENABLED=true` on top of it and `TEACHER_TOPICS_ENABLED=true` on top of `TEACHER_ACTIVITY_ENABLED=true` in `backend/.env`; both default to `false` and are used with fictitious data only (TD-073, TD-074). The Playwright dev server sets both for the mocked suite. Reading bookmarks at ingestion is not behind a switch and stores no student data; documents uploaded earlier get topics only if their teacher defines them.

The experimental view of topics worth reviewing (change `learning-difficulty-signals`) needs `TEACHER_SIGNALS_ENABLED=true` in `backend/.env` and `VITE_TEACHER_SIGNALS_ENABLED=true` in `frontend/.env`, on top of the activity and topics settings; both default to `false`. It reads the text of students' questions in memory and is **for fictitious data only** (TD-078 to TD-082). It has no migration. It counts only ended weeks, so questions asked today do not appear.

The experimental suggestions for the teacher (change `teacher-pedagogical-recommendations`, route `/subjects/:subjectId/activity/recommendations`) need `VITE_TEACHER_RECOMMENDATIONS_ENABLED=true` in `frontend/.env` on top of the three public switches above, and the three backend settings, because the view is composed in the browser from the topic ranking and the learning signals. It defaults to `false`, is not a security control (turning it off does not turn off those two endpoints), adds no endpoint, storage or migration, calls no model and is **for fictitious data only** (TD-083). The Playwright dev server sets it for the mocked suite.

> **Migration `0009` and a mounted working tree:** the Compose services mount `backend/app` and `docker compose up` runs `migrate`. Starting this code against an existing volume applies `0009` to it, and a worker that restarts with this code against a database without `0009` fails the ingestion of every PDF that has bookmark topics. Until applying it to a database is authorised, run it in disposable containers, or from a separate git worktree that no running container mounts.

> **Migration `0010` and a mounted working tree:** this code reads two new columns of `users` on every authenticated request, so running it against a database without `0010` breaks sign-in for everybody. A mounted checkout that switches to it must apply the migration first (it has **not** been applied to any persistent database; that needs its own authorisation and a verified backup).

#### Consent withdrawal: rolling back and restoring (change `personal-data-erasure`)

A withdrawal empties `users.consent_version` and keeps the version in `consent_withdrawn_version`, so the release before `0010` also refuses a withdrawn user (verified on a disposable cluster: that release signed the user in, showed no accepted version and answered the chat 403 `CONSENT_REQUIRED`).

- **Reverting only the code** needs no data step, but at `0010` the earlier release's `db-migrate` fails (`CommandError`, it does not know the revision) and its `db-verify` reports the extra column privileges of the new columns. Because `backend` waits for `migrate` to succeed, a plain `docker compose up` of that release would not start the API (inferred from `docker-compose.yml`, not run with Compose).
- **Returning to the earlier schema**, in this order: stop `backend` and `worker`; export the withdrawal evidence if it must be kept (`SELECT id, consent_withdrawn_at, consent_withdrawn_version, consent_accepted_at FROM users WHERE consent_withdrawn_at IS NOT NULL`, into a restricted location with a stated retention); run `db-migrate --downgrade 0009` **with the new code**; only then switch to the earlier code and run its `db-migrate`. The downgrade drops the two columns and nothing else: withdrawn users stay without an accepted version. After a later upgrade they are shown the "policy changed" wording.
- **After restoring a backup**, withdrawals made after the backup are lost and those users count as consenting again. Apply them again from the application log lines `consent withdrawn id=<uuid>` written since the backup, unless a later `consent recorded` line exists for the same account (both lines are written only after the commit). For each one, as the migrator or the administrator, with the time of the log line:

  ```sql
  UPDATE users
     SET consent_withdrawn_version = consent_version, consent_version = NULL, consent_withdrawn_at = '<time of the log line>'
   WHERE id = '<uuid>' AND consent_version IS NOT NULL;
  ```

  This is possible only while those logs exist (container logs are lost when the container is recreated). The statement has not been rehearsed on a restored backup.

#### Account deletion: grants, backups and restore (change `personal-data-erasure`)

`DELETE /users/me` (current password in the body, `ACCOUNT_DELETE_RATE_LIMIT`, default `5/minute` per account, in memory and per process) needs no migration, but the API role needs the `DELETE` grant on `users`: run `python -m app.cli db-migrate` (it applies the matrix) and a clean `python -m app.cli db-verify` **before** the API of this version takes traffic, because without the grant a deletion answers 500 and rolls back. The same run removes the three unused CLI grants on the conversation tables (TD-058). Neither has been applied to any persistent database; that needs its own authorisation and a verified backup.

**Explanation preferences** (change `student-learning-profile`, experimental, **fictitious data only**). `STUDENT_PREFERENCES_ENABLED=false` by default (`backend/.env.example`). Off, `GET` and `PUT /api/v1/subjects/{id}/preferences` answer 404, the chat ignores any stored row and does not read the table, but `DELETE /api/v1/subjects/{id}/preferences` and `DELETE /api/v1/users/me/preferences` keep working so a student can always remove what was stored. It needs migration `0011` and its grants **before this code takes traffic, whether the setting is on or off**: the removal of an enrolment now deletes the student's row of that subject, so without the table or the `DELETE` grant a teacher's unenrolment and both deletion routes answer 500. Run `python -m app.cli db-migrate` and a clean `python -m app.cli db-verify` first (neither has been applied to any persistent database; that needs its own authorisation and a verified backup). Reverting only the code needs no data step; `db-migrate --downgrade 0010` drops only the table and its rows. A restore of a backup brings deleted preferences back (TD-087, TD-085). The legal opinion on profiling (R-D10) still blocks any real student. Interface (Pull Request 2): the build variable `VITE_STUDENT_PREFERENCES_ENABLED=false` by default (`frontend/.env.example`; only the exact value `true` turns it on) shows, in the chat page of a subject, the panel where a student reads, saves and removes the choices; it is not a security control, the backend setting decides. The account page offers every student "Borrar todas mis preferencias" **whether the variable is on or off** (decision Q11), because the backend deletion works with its own switch off. With the variable on, the privacy policy page and the consent screen also show draft lines about the preferences (pending the owner's approval of the wording; the policy version stays `2026-10-v1`, TD-087 (a)). The panel reads and writes through the API only and stores nothing in the browser.

- **Backups are not rewritten.** A deletion does not touch dead tuples, the write-ahead log, dumps or replicas made earlier (as TD-029), and restoring a backup brings deleted accounts and withdrawn consents back.
- **After restoring a backup**, apply again the deletions made since it: the application logs `account deleted id=<uuid>` only after the commit. For each such line, with the migrator or administrator identity (the API role must not be used for this):

  ```sql
  DELETE FROM users WHERE id = '<uuid>';
  ```

  Apply the withdrawals logged since the backup first or after, as described above, but never a withdrawal for an account that is gone. This is possible only while those logs exist (container logs are lost when the container is recreated). The statement has not been rehearsed on a restored backup.
- A teacher who owns subjects cannot delete the account (409): someone with database access must delete or reassign the subjects first, which also deletes their material and their students' conversations.

> **Local databases created before migration `0002` was final:** the migration gained the `ck_users_email_ascii` check before being merged; run `docker compose exec backend alembic downgrade -1 && docker compose exec backend alembic upgrade head` (it drops the `users` table, so only for development data).

> **Upgrading an existing checkout:** the backend now refuses to start without a valid `JWT_SECRET`. Add one to your local `backend/.env` (never commit it) and run `alembic upgrade head`.

The variables above are read only through `core/config.py`: `WorkerSettings` (what the worker reads) and `Settings` (the API, which extends it with authentication, CORS and the upload limits). They are documented with placeholders in the three example files, and tests keep each example equal to the defaults of its settings class, free of secrets, and in agreement with Compose and `.gitignore`.

**`DATABASE_URL` appears in `backend/.env` and in `backend/.env.worker` with different users:** the same host and database, `asistente_app` in the API file and `asistente_worker` in the worker file, each with its own password (`DB_APP_PASSWORD`, `DB_WORKER_PASSWORD` of `backend/.env.roles`); neither is the administrator of `backend/.env.db`. The risk is drift: after changing a password in one file, that service fails to connect with an authentication error in its log, never silently. Change `.env.roles` and the service file together, then recreate the service. `POSTGRES_PASSWORD` only takes effect when the data volume is created; to change the password of an existing database use `ALTER ROLE` first and recreate the container (a container keeps the environment it was created with, lesson L29).

> **State of this machine (TD-040 in `technical-debt.md` records the former state):** since the real run of 2026-11-14 the API and the worker connect as `asistente_app` and `asistente_worker` (see "State after the real run" in section 3). The code refuses to start as a PostgreSQL superuser: the development `backend` service mounts `backend/app` and runs Uvicorn with `--reload`, so a file edit while it runs triggers a new start, and the worker has `restart: unless-stopped`, so a service given an administrator URL exits (the worker with code 2) and is restarted in a loop until it is given its role (the identity is checked before the embedding model is loaded, so the loop is cheap): "the database connection uses a PostgreSQL superuser: refusing to start". The API also refuses to start when the database is down at boot, because it cannot prove its identity; `depends_on` with the health check of `db` avoids it in Compose. Never work around the refusal with the test-only `ALLOW_SUPERUSER_DATABASE_ROLE`.

> **Upgrading an existing checkout (hardening before group 16):** the worker and the database used to receive the whole `backend/.env`. Now run `cp backend/.env.worker.example backend/.env.worker` and `cp backend/.env.db.example backend/.env.db`, copy the real `DATABASE_URL` into `.env.worker` and the three `POSTGRES_*` values into `.env.db` (the same ones as before, so the existing data volume keeps working; _historical: the worker of a stack that still uses the administrator is refused by the code of `database-least-privilege` until the roles are adopted, see the note on the state of this machine_), keep any worker tuning you had in `.env` (`INGESTION_*`, `PDF_CHILD_*`, `EMBEDDER_*`) in `.env.worker`, and recreate the containers. `backend/.env` can keep its old lines: the API ignores what it does not read. `alembic` and `python -m app.cli` read the API settings, so run them in the `backend` container (or with `JWT_SECRET` set), not in the worker. The administrator URL in these files applied only until the roles were adopted (2026-11-14); the examples already carry the restricted users. _(planned)_ The Gemini and chat variables are added by the change that first uses them.

## 2. Run the full stack

> **Warning (database roles).** `docker-compose.yml` starts `bootstrap` and `migrate` before `backend` and `worker`. A checkout without `backend/.env.roles` and `backend/.env.migrate` fails at `bootstrap` at once and leaves `backend` and `worker` created but **not started**, and `up` may recreate them. On the development machine of the project the real files exist and the database was adopted (2026-11-14), but the full flow (`docker compose up` with both one-shots) has **not been exercised there**: the stack was moved with `up -d --no-deps --force-recreate` of `backend` and `worker`, and the database container was recreated alone on 2026-11-15. `bootstrap` re-sets the four working-role passwords from `.env.roles` on every run and refuses an administrator URL that no longer authenticates, so `ADMIN_DATABASE_URL` must always hold the current administrator password. `ps`, `logs`, `exec` and `down` keep working (never `down -v` on a database with data). Before the first full `up` on a machine that holds data, check the services state, take a verified backup and follow the preconditions of section 3. Needs Docker Compose 2.24 or newer (`env_file` with `required`); env-file values are interpolated, so a password containing `$` is altered: avoid it.

> **Warning (migrations run without asking).** `docker compose up` runs `migrate`, which upgrades the database to the head of its **image**, with no confirmation and no backup; `docker compose run --rm cli ...` starts the same one-shots because `cli` depends on them (`--no-deps` skips them). Building the images from this code (`up --build`) therefore applies every migration the database does not have yet. On an existing database that is behind, for example at `0009`, that is `0010` to `0013` in one run: `0010` and `0011` change what the application reads and writes (see their notes), `0012` adds the table of model usage metering, which stays unused while the setting is off, and `0013` adds the account role `admin`, unused until `create-admin` runs. Check the revision first, take a verified backup and get the owner's authorisation (section 3, dangerous operations). To return to an earlier release, downgrade with the newer image first (`db-migrate --downgrade <revision>`): the earlier one does not know the newer revisions and its `migrate` fails.

```bash
docker compose up --build
```

Services: `db` (PostgreSQL 15 + pgvector, published on `127.0.0.1:5442`), `backend` (FastAPI on 127.0.0.1:8000, docs at `/docs`; no auto-reload, run `docker compose restart backend` after editing `app/`), `worker` (the ingestion worker, no published port, 4 CPUs and 2 GiB; see [Document ingestion](#document-ingestion-worker-model-and-limits)), `frontend` (Vite on 127.0.0.1:5173; file polling is enabled inside compose because bind mounts on Windows do not emit change events).

The database image is pinned to `pgvector/pgvector:0.8.7-pg15` (PostgreSQL 15 with pgvector 0.8.7) in `docker-compose.yml` and in the CI service, so the extension version no longer changes silently; the digest of this tag was identical to the previous floating `pg15` tag when it was pinned, so existing data volumes keep working. To move to a newer pgvector, change the tag in both files together, rerun the magnitude experiment in `openspec/changes/archive/2026-11-08-documents-schema-pgvector/reports/` (or its archived copy) because the valid vector range depends on the pgvector version, and run `ALTER EXTENSION vector UPDATE;` in each database after the new container starts.

`db` creates two databases on first start: `asistenteia` (development) and `asistenteia_test` (integration tests only). The init script runs only when the data volume is created; if the volume already existed, run `docker compose down -v` (deletes data) or `docker compose exec db createdb -U <POSTGRES_USER> asistenteia_test`.

If port 8000 or 5173 is already used by another application, see [Ports already in use](#ports-already-in-use) instead of changing the project's defaults.

The first build of both the `worker` and `backend` (API) images downloads the embedding model once per target, at a pinned revision verified by hash (`backend/docker/fetch_model.py`), and bakes it into the image. The worker image is larger (about 3.2 GB with the CPU-only `torch`); the API image includes the `embedding` extra (sentence-transformers and, because it depends on it, the same CPU-only `torch`) but not `ingestion`; its size has not been measured for this change. Both run with the hub offline: nothing is downloaded at runtime. The API loads the embedder at startup to serve RAG queries; the worker loads it for document ingestion. Memory requirement: the API process needs about 700 MiB additional memory when the model is loaded.

## 3. Database

```bash
docker compose exec backend alembic upgrade head      # apply migrations (manual, not run on startup)
docker compose exec backend alembic downgrade -1      # revert last migration
```

**Compose flow of the database roles** (change `database-least-privilege`, group 6). `docker-compose.yml` now starts `db` (healthy) -> `bootstrap` (completed) -> `migrate` (completed) -> `backend` and `worker`. `bootstrap` runs `db-bootstrap` with `backend/.env.roles` (administrator URL and the four role passwords); `migrate` runs `db-migrate` with `backend/.env.migrate` (the migrator URL only). Rules that matter:

- Both are one-shots that exit (`restart: "no"`); each **runs on every `up`** (a plain `up` starts finished containers again), so both are idempotent. They are in the default profile on purpose.
- They run the code of the **image**, not your working tree: after `app/` or `alembic/` change, use `docker compose up -d --build`.
- If either fails, `backend` and `worker` are created but never started. Read why with `docker compose logs bootstrap migrate`; after fixing the cause, `docker compose up -d` repeats the flow.
- **The development API runs without `--reload`** (decision of 2026-11-17, evidence in `openspec/changes/archive/2026-11-17-chat-rag-endpoint/reports/2026-11-17-round5-m2-backend.md`). With `--reload` and `./backend/app` bind-mounted, every edit of the working tree restarted the API of the running container: a container created before a change kept serving the new code with its old environment and image, crashed on every reload (127 of 145 reloads in one case) while `docker compose ps` still said `Up`, and its file watcher can fail (`watchfiles ... Cannot allocate memory`), which stopped it. Apply a code edit with `docker compose restart backend` (the mount supplies the new code; it does not apply a changed environment or image, see the next bullet). The mount stays.
- `docker compose restart <service>` keeps the environment the container was created with: **`restart` does not apply a changed environment**. A changed `.env*` file or credential needs `docker compose up -d`, which recreates the services whose environment changed (this is also how a rotated password reaches a service).
- The flow was proved on disposable clusters (the cold start of the planned flow, the rehearsal on a restored backup and the CI privilege gate). On the development machine the stack was moved after the adoption with `up -d --no-deps --force-recreate` of `backend` and `worker` (2026-11-14); a plain `docker compose up`, which runs `bootstrap` and `migrate`, has not been exercised there yet (see the warning in section 2).

**Migrations go through `python -m app.cli db-migrate`** (change `database-least-privilege`, groups 3 and 4). `alembic/env.py` reads `MIGRATION_DATABASE_URL` (never `DATABASE_URL`) and refuses an online run without an explicit URL, because the privileges of a recreated table vanish unless the grants run afterwards. The two commands above therefore stop working once the image contains this change; they keep working in the containers that exist today, which were built before it. The commands of the new tooling (all of them read only their own file, none needs `JWT_SECRET`):

```bash
python -m app.cli db-bootstrap [--database asistenteia]   # administrator: roles, access, extension (.env.roles)
python -m app.cli db-adopt [--database asistenteia]       # dry run; add --apply to change ownership (.env.roles)
python -m app.cli db-adopt --rollback [--remove-roles]    # give the objects back (and drop the roles)
python -m app.cli db-migrate [--downgrade REVISION]       # Alembic as the migrator, then the grants (.env.migrate)
python -m app.cli db-grants                               # only the grants, in one transaction (.env.migrate)
python -m app.cli db-verify                               # read-only; exit 1 on any difference (.env.migrate + .env.roles)
python -m app.cli db-audit-purge                          # delete audit records older than 365 days (.env.migrate)
```

`db-bootstrap`, `db-adopt --apply` and `db-migrate` were run against the development database once, on 2026-11-14 (stages S22 to S25 of the real run, each with the owner's explicit authorisation, with the API and the worker stopped); `db-verify` ran afterwards without findings and is the read-only check to repeat after any later change. `db-adopt` never runs by itself.

**Dangerous operations: mandatory preconditions** (`db-bootstrap` on a real cluster, `db-adopt --apply`, `db-adopt --rollback --apply`, `--remove-roles`, `db-migrate --downgrade`). Do not start one until every item is true and written down with its evidence:

1. **Owner's explicit authorisation** for that command on that database, in writing, for that session only.
2. **A verified backup** that exists before the command: file size and checksum recorded, `pg_restore --list` readable, and a restore into a disposable server proved at least once (group 16). A backup that was never restored is not a backup.
3. **Unambiguous cluster and database**: print `host:port`, `current_database()`, `inet_server_port()`, the data volume name and the container name, and compare them with what the owner named. `postgres`, `template0` and `template1` are refused by the commands; the cluster itself is not checked for you.
4. **Services stopped when the command needs it**: the API, the worker and the CLI for adoption, its rollback and role removal; the commands refuse while a role holds a session, but a stopped service must not restart in the middle (a restart as the administrator is refused by the code, as a restart under a dropped role would fail).
5. **A written rollback plan** before the first statement: for adoption `db-adopt --rollback` for that database (it acts on that database only; repeat it for every database where it reports remaining objects), what is restored from the backup if it fails, and who decides.
6. **Roles and ownership validated** before and after: `db-verify` (it must show no findings after adoption and none new after a rollback), the owners of the seven tables and of the enum types, the row counts, and the catalog fingerprint.
7. **Evidence before and after**, saved outside the secrets: the output of the commands (they print no secret), the counts, the owners and the revision, plus the time and the person.

The detailed plan for the real run (runbook, backup and recovery, credentials order, GO/NO-GO checklist, tested rollback and the tools `prepare_env_files.py`, `snapshot_*.sql`, `compare_snapshots.sh`, `restore_public_*.sql`, `compose.rollback.override.yml`) is in `openspec/changes/archive/2026-11-16-database-least-privilege/reports/group-17a/` (prepared in group 17A). Its execution on the development database on 2026-11-14 is recorded in `reports/2026-11-14-step-17b-window-closure.md` and `reports/2026-11-14-step-17b5-functional-closure.md` of the same change. **Where each procedure lives** (not repeated here): the runbook and the rollback of the real run in `reports/group-17a/runbook-17b.md` and `reports/group-17b/recovery-matrix.md`; the rotation of the administrator password and its recovery table in `reports/group-17b/rotation/README-17b6.md`; the rotation of the migrator password in `reports/2026-11-14-sec-17b-01-migrator-password-exposure.md`. After the change is archived these folders move to `openspec/changes/archive/`.

Known limits of the procedure, recorded in `docs/technical-debt.md` (TD-044), which is **open**: they are documented, neither remediated nor expressly accepted by the owner (no formal acceptance exists). The rollback returns the ownership and drops the grants of the runtime roles, but it does not restore the access that the bootstrap removed from `PUBLIC`: that recovery is a manual step, documented and rehearsed in 17A (`restore_public_cluster.sql` and `restore_public_schema.sql`), and its automation is pending. The other limits: the row counts of the adoption run inside the exclusive-lock transaction (fine for the empty development database, to be rethought before a large one); the rollback runs one connection per statement and can stop half way (it is idempotent: run it again); the bootstrap closes `PUBLIC` on every database of the cluster, so do not run it on a shared cluster; the grants run after Alembic and not inside its transaction, so after a column is added the column is visible to a table-level grant until `db-migrate` finishes (always use `db-migrate`, never `alembic upgrade` alone, which `alembic/env.py` refuses).

**Credential protection (database).** Rules for every file above and for any tool that touches them:

- The real `backend/.env*` files are git-ignored and are never committed, copied into an image, attached to a report or pasted into a conversation; the reports of this change contain variable **names**, never values. On Windows each real file has an owner-only ACL (inheritance disabled, one rule for your user): check it with `powershell -NoProfile -ExecutionPolicy Bypass -File openspec/changes/archive/2026-11-16-database-least-privilege/reports/group-17c/tools/secure_file_acl.ps1 -Path <file> -Rights Modify -VerifyOnly` and apply it by dropping `-VerifyOnly`.
- Each service reads only its own file. The administrator password exists only in `.env.db` (the `db` container), `ADMIN_DATABASE_URL` of `.env.roles` and the host-only `.env.test`, never in the API or worker files. `POSTGRES_PASSWORD` only takes effect when the data volume is created.
- Never show output that can echo a connection string: the URL parser of a database driver can print its input in an error (incident SEC-17B-01, TD-050), so one-off scripts catch exceptions and print only their type; the rotation tools do this by design.
- A password is rotated with the tools of `reports/group-17b/rotation/`, never by editing files by hand: they change the database first and the files second, keep a verified backup of the old files and scan the containers for the old value. A container keeps the environment it was created with (lesson L29), so after a rotation recreate only the service concerned.
- The copies of the files taken before the real run (`backend/.env*.pre-17b`) keep the old values; they are git-ignored and their clean-up is a separate decision of the owner (TD-038, `reports/group-17b/operational-decisions.md`).

Migration `0004` creates `documents`, `document_chunks` and the `document_status` type. A development database created before it stays at `0003` until you rebuild the backend image (`docker compose up -d --build backend`, or `docker compose build backend` followed by `docker compose run --rm --no-deps backend alembic upgrade head`) and apply the migration. Its `downgrade` drops both tables **with their data**, so use it only on development data, and take a `pg_dump -Fc` first if the database holds anything you want to keep. After a pgvector upgrade, also run `ALTER EXTENSION vector UPDATE;` (see section 2).

Before applying `0004` to a database that was not built from `0003` by Alembic, check that no stale `document_status` type exists (the migration creates it only if absent, so a leftover with other labels would not be noticed; TD-028):

```sql
SELECT t.typname, array_agg(e.enumlabel ORDER BY e.enumsortorder) AS labels
FROM pg_type t JOIN pg_enum e ON e.enumtypid = t.oid
WHERE t.typname = 'document_status' GROUP BY t.typname;
```

No row is expected before the migration. After it, the labels must be exactly `pending, processing, ready, failed` in that order. If a row exists before the migration, inspect what uses the type, then drop or rename it before running `alembic upgrade head`.

Local backups of the development database (for example the dump taken before applying `0004`) are kept outside the repository and outside temporary directories, for example under `%USERPROFILE%\Backups\AsistenteIA\` with permissions restricted to your user; verify the SHA-256 after copying and with `pg_restore --list`. A container's `/tmp` is not durable. Do not delete a backup until the change that produced it has been merged and the owner of the project agrees.

**Never run `alembic downgrade` below `0005` with documents or jobs in flight.** The downgrade drops `ingestion_jobs` and `documents.error_code` but leaves the documents in `pending` or `processing`: after the next upgrade they stay `pending` for ever (the worker's claim and sweep both start from the job), they still count toward the 50 documents of the subject, and `failed` documents lose their `error_code` (the fixed message stays). Preflight that must pass before any downgrade (run it against the database you are about to change; it blocks the operation when it finds work in flight):

```bash
docker compose stop backend    # no new uploads; leave the worker running so it can finish
docker compose exec -T db psql -U asistente -d asistenteia -tAc "SELECT count(*) FROM documents d LEFT JOIN ingestion_jobs j ON j.document_id = d.id WHERE d.status::text IN ('pending','processing') OR j.payload IS NOT NULL" | grep -qx 0 \
  || { echo 'BLOCKED: documents or jobs in flight; wait for them or delete them first'; exit 1; }
```

If it prints `BLOCKED`, let the worker finish (or delete the documents from the application) and repeat the check; when it passes, run `docker compose stop worker` and then the downgrade. This procedure is documentation only: the migration itself was not changed.

Migration `0005` creates `ingestion_jobs` and adds `documents.error_code` with its check (see `data-model.md`). It has been verified on the isolated test database, on a scratch database for the upgrade/downgrade round trip and on a disposable PostgreSQL container during the manual verification of the change. **On 2026-11-12 the owner approved applying it to the local development database `asistenteia`, and it was applied** (see "State of the local development environment" below). It has not been applied anywhere else and there is no production environment. Any other database needs the same separate, explicitly approved operation, with a verified backup (`pg_dump -Fc`, SHA-256, `pg_restore --list` and a restore test in a disposable server before the upgrade) and a recovery procedure (`alembic downgrade 0004` for the schema; restoring the verified backup for data). The `downgrade` of `0005` drops `ingestion_jobs` with the jobs in flight and their bytes.

#### State of the local development environment (2026-11-12)

This describes the Compose stack of one development machine. It is not a production or a shared environment (none exists). The three kinds of information are kept apart: this table is the **current state**; the plan that follows is the **reproducible procedure** for another database (a new environment built from `main` simply runs `docker compose run --rm --no-deps backend alembic upgrade head` on an empty database); the **recovery procedure** is in sections 5 and 5b of that plan.

| Item | State |
|---|---|
| Database `asistenteia` | revision `0005` (applied with `alembic upgrade head` from the rebuilt backend image: `Running upgrade 0004 -> 0005`); `alembic check` clean; the catalog equals the rehearsal on the restored backup; PostgreSQL 15.19, pgvector 0.8.7; no application rows |
| Backup before the change | `pg_dump -Fc`, SHA-256 verified, `pg_restore --list` readable (51 entries), kept outside the repository with restricted permissions and a second verified copy in the owner's personal cloud storage (schema only, no rows) |
| Recovery rehearsal | restored into a disposable PostgreSQL 15.19 + pgvector 0.8.7 (identical catalog and rows, revision `0004`), then `upgrade 0005`, `alembic check`, `downgrade 0004` (identical to the restored state) and `upgrade 0005` again (identical to the first upgrade) |
| Images | rebuilt from `main` (`f455234`) and tagged `main-f455234`; `asistenteia-backend:latest` and `asistenteia-worker:latest` now point to them; the previous images are kept as `:pre-0005`; `alembic heads` reports `0005` in both and the code equals `main` |
| Services | `db` and `worker` running and `healthy` (worker: 4 CPUs, 2 GB, model loaded offline, connected to the database, no restarts); `backend` (API) and `frontend` stopped. A temporary Compose override outside the repository published the API only on `127.0.0.1:18080` for the validation below, because another project of the machine holds 8000 and 5173 (see "Ports already in use") |
| Functional validation | with the API and the worker, using synthetic data deleted afterwards: 45 of 45 checks of authentication, authorisation and uploads (TXT, Markdown and PDF answer `202` and reach `ready`; the chunks are stored; every embedding has 384 dimensions; the temporary bytes are cleared) and 17 of 17 checks of deletion (chunks and jobs removed, tables back to zero). `ChunkRepository.find_similar` was exercised **through code inside the worker container with the real model**, not over HTTP: no retrieval endpoint exists yet, and chat and RAG are not implemented. The logs held no token, password or document text. The detailed working report is kept outside the repository |
| Environment of the `db` container | it was recreated on 2026-11-12 (see the finding below); it now holds only `POSTGRES_USER`, `POSTGRES_PASSWORD` and `POSTGRES_DB` besides the variables of the image |

**Finding (fixed on 2026-11-12): a container keeps the environment it was created with.** The `asistenteia-db-1` container had been created on 2026-10-28, before the environment files were split (commit `172288a`), so besides `POSTGRES_*` it still carried `JWT_SECRET`, `DATABASE_URL`, `TEST_DATABASE_URL`, `CORS_ORIGINS`, `APP_ENV` and `LOG_LEVEL` of the API, although `docker-compose.yml` already gave it only the `POSTGRES_*` variables of `backend/.env.db`. It was found while checking the secrets of the worker. The fix was a controlled recreation: worker stopped, `docker compose up -d --no-build --no-deps db` (a `--dry-run` first showed that only `db` would be recreated), worker started again. The image (PostgreSQL 15.19, pgvector 0.8.7), the volume `asistenteia_db_data`, the port and the network were kept; the catalog, the rows and the revision `0005` were identical before and after, and the worker came back `healthy` with no restarts. No value was printed or recorded. Removing a variable from a container does not rotate it: the values were not changed (TD-038), and the shared superuser account (TD-030) is unchanged and still open.

#### State after the real run of `database-least-privilege` (2026-11-14 and 2026-11-15)

| Item | State |
|---|---|
| Database `asistenteia` | revision `0006` (server default `student` on `users.role`); `db-verify` without findings; application tables with 0 rows (the synthetic data of the functional check was removed) |
| Roles and ownership | the five identities of `data-model.md` ("Database identities and privileges"); the nine objects owned by `asistente_migrator`; `PUBLIC` without privileges |
| Services | `backend` as `asistente_app` and `worker` as `asistente_worker`, both operating; one session of each role and none of the administrator |
| Real run | 2026-11-14, window 18:30-20:00, stage by stage under the owner's authorisation: bootstrap, adoption, migration `0005` to `0006` with the grants, `db-verify`, recreation of `backend` and `worker` (about 36 minutes of unavailability), 25 of 25 functional checks |
| Credentials | the migrator password was rotated on 2026-11-14 (SEC-17B-01) and the administrator password on 2026-11-15, after which only the `db` container was recreated keeping the volume `asistenteia_db_data`; `JWT_SECRET` has **not** been rotated (TD-038) |
| Backups and recovery | two verified copies of the dump taken before the real run, kept outside the repository; the `backend/.env*.pre-17b` copies and the `:pre-17b` image tags of `backend` and `worker`; the git recovery refs. Nothing was deleted and the clean-up of the `*.pre-17b` copies is not authorised |
| Not exercised on this machine | a plain `docker compose up` (the one-shots `bootstrap` and `migrate`), see the warning in section 2 |

#### State after the upgrade to `0016` (2026-12-13)

| Item | State |
|---|---|
| Database `asistenteia` | revision `0016`; `db-verify` without findings, no drift; data unchanged by the upgrade |
| Services | `backend` and `worker` restarted on the code of `main` at `5ea14d5`; `db` and `frontend` not restarted; optional features off; no administrator account |
| Rollback | image tags `:pre-0016`; two verified copies of the dump taken in the window, outside the repository |
| Checked by the owner (2026-12-13) | sign-in with an existing account and access to a subject: PASS |
| Audit purge | first run by hand on 2026-12-13; the same day the scheduled task `AsistenteIA audit purge` was registered and run once (`result=ok`, nothing older than 365 days). It uses the Compose files it was registered with: register it again after an upgrade |

Evidence: report `2026-12-13-local-upgrade.md` of the change `operator-audit-and-cli-guard`.

#### State after the upgrade to `0018` and the upgrade scripts (2026-12-15)

| Item | State |
|---|---|
| Database `asistenteia` | revision `0018` (change `practice-assessment`); `db-verify` without findings, no drift; data unchanged by the upgrade; the two new tables empty |
| Code | the deployment worktree `AsistenteIA-upg-wt` (detached) at `main`; the three application containers were stopped and started again, nothing recreated |
| Optional features | all off, including `PRACTICE_HISTORY_ENABLED` and `VITE_PRACTICE_HISTORY_ENABLED` |
| Privacy policy | version `2026-12-v1`: every student accepts it again, with the features on or off |
| Rollback | image tags `:pre-0018`; the dump of the window in two verified copies, outside the repository |
| Audit purge | unchanged: the scheduled task keeps its Compose files and the `0016` cli image; rehearsed at `0018` on a copy |

**Upgrade scripts (kept outside the repository, in the owner's `AsistenteIA-local` folder).** One script per window; each one is read-only unless it is started with an explicit mode, and none of them runs `bootstrap`, `compose start` or `compose up`.

| Script | Status |
|---|---|
| `window-0019.sh` | **current template** (run on 2026-12-18; copy it for the next window). Modes: no argument = read-only preflight; `--rehearse` = preflight, a read-only dump and the whole upgrade, downgrade and upgrade on a disposable, network-isolated cluster (live database and services untouched); `--execute` = the window (the owner's authorisation is needed) |
| `window-0018.sh` | run on 2026-12-15; it names the commits, revision and tables of that window. Do not rerun it |
| `window-0016.sh`, `window-0017.sh`, `update-code.sh` | **historical.** Already run in December 2026; they name commits, images and removed worktrees of that time and refuse to start unless `HISTORICAL_SCRIPT_OK=1` is set. Do not reuse them: copy `window-0019.sh` |
| `cleanup-0016.sh` | helper sourced by the window scripts; still used |
| `validate-cli-0019.sh` | **template to validate a new CLI image** (see "CLI image `0019`" below). Builds the image under a new tag and runs every check on a disposable, network-isolated restore of the last window dump; the live database, the stack and the scheduled purge are not touched. Copy it for the next CLI change |

The sequence of `window-0019.sh --execute` (the same as `window-0018.sh`), each step stopping the script on failure: preflight (every referenced path exists, the main folder is clean at the target commit, the deployment worktree is clean at the running commit, the database is at the expected revision, the features are off, the dependencies and Compose files are unchanged between both commits, the rollback tags `:pre-<revision>` exist) → stop the three application containers → dump with roles and per-table fingerprints, two copies, checksums → rehearsal on the restored dump (upgrade, `db-verify`, grants, downgrade with the same data, upgrade, `alembic check`, scheduled purge) → `db-migrate` → `db-verify`, drift check, data unchanged, grants as designed → deployment worktree to the target commit → start the same containers → health, `401` without a token, the new routes served, `db-verify`, features still off, data unchanged, no errors in the logs. Before a failed migration the script starts the containers again; after it, it restarts nothing and prints how to go back.

**To prepare the next window** (change `<n>`): build the migrate image from `main` (`docker build --target api -t asistenteia-migrate:<n>-candidate backend`), tag the current images `:pre-<n>`, copy `window-0019.sh` to `window-<n>.sh` with its Compose override, update the revisions, commits, image id, the tables excluded from the data fingerprint, the expected grants and the checks of the new code, and run the preflight and `--rehearse` before asking for authorisation. The gate scripts (`alembic_check.py`) are read from the main folder, the code from `AsistenteIA-upg-wt`: a script must never mention the worktree of a change (see "Worktree lifecycle" in `base-standards.md`, and TD-108). The downgrade of `0018` deletes every saved practice.

#### State after the upgrade to `0019` (2026-12-18)

Authorised by the owner for the persistent database and the local stack, with all switches off. Change `activity-student-eligibility` (PR #136) and the archive of the six activity changes (PR #137); main at `257b738`.

| Item | State |
|---|---|
| Database `asistenteia` | revision `0019`; `db-verify` without findings, no drift; the fingerprints of the 17 data tables equal before and after; the table `student_metrics_eligibility` is empty (nobody is approved, so every teacher aggregate stays withheld) |
| Code | the deployment worktree `AsistenteIA-upg-wt` (detached) at `257b738`; the three application containers were stopped and started again, nothing recreated; the database container was not restarted |
| Optional features | all off (none of the three application containers has an `*_ENABLED` variable on) |
| Script | `window-0019.sh --execute` (preflight, backup with checksums in two folders, rehearsal on the restored dump, `db-migrate`, verification, code, start, checks); the previous rehearsal on a disposable copy passed the same day |
| Rollback | image tags `:pre-0019` (the `migrate` one is the `0018` candidate that ran before); the dump of the window in two verified copies. To go back: the downgrade to `0018` with the `0019` migrate image first, then `git checkout --detach da2b7ab` in `AsistenteIA-upg-wt` and start the three containers; the downgrade deletes the eligibility rows and the audit rows of `eligibility_add` and `eligibility_del` (none existed at the time of the window) |
| Audit purge | unchanged: the scheduled task keeps its Compose files and the `0016` cli image; rehearsed at `0019` on a copy |
| Not done | no student is approved and no switch is on. The `cli` image was rebuilt afterwards (see "CLI image `0019`"); approving real students stays blocked (R-D10, TD-003, TD-072, legal evaluation) |

Two changes to the script found while preparing it: the data fingerprint compares the tables of saved practice (they exist since `0018`) and leaves out only the new table, and the check that the script names no worktree of a change now uses the absolute path of the script (with a relative one it read nothing).

#### CLI image `0019` (2026-12-18)

The operator commands `approve-student` and `revoke-student` need an image built from the code of `0019` or later. The owner authorised rebuilding it on 2026-12-18, with no student approved and every switch off.

| Item | State |
|---|---|
| Image | `asistenteia-cli:0019-candidate`, built from `main` with `docker build --target api -t asistenteia-cli:0019-candidate backend`. It has the same layers as `asistenteia-migrate:0019-candidate` (compare `RootFS.Layers`: the image ids differ only by build metadata) |
| Service | `compose.0019.override.yml` (outside the repository) sets `cli` and `migrate` to the `0019` images. The `cli` service has the profile `cli`: to resolve it use `--profile '*'` and `--project-directory` set to the main folder, whose `.env` files Compose reads |
| Scheduled purge | unchanged. Its `config.json` lists only `compose.upgrade.override.yml` and `compose.0016.override.yml`, so it keeps resolving `migrate` to the `0016` image; the validation shows that image still purges at `0019` and keeps the eligibility audit rows |
| Tags | a new tag only: `:latest`, `:pre-0019` and the `0016` images were not moved |

**`validate-cli-0019.sh`** (32 checks, no argument): the main folder is clean at `origin/main` and has no backend or frontend change since the running commit; the image builds under the new tag, has the same layers as the migrate image and has both commands (the `0016` image does not); a disposable restore of the window dump is migrated to `0019` and checked with `db-verify`; under the real `asistente_cli` role it approves one account, repeats it (nothing changes), refuses a teacher, refuses a batch with one wrong line without changing anything, approves a batch, revokes both and leaves the table empty; each change leaves one audit row, with no email in the rows or in the output; the `0016` migrate image runs `db-audit-purge` on the copy and keeps every recent eligibility row; finally, the purge configuration, the runner, the Compose files and the old image ids are the same as before. Accounts are fictitious and exist only inside the copy; the cleanup removes only what carries the label of the run. It never reads or writes the live database.

To use the commands on the local stack (only with the owner's authorisation to approve accounts, and with fictitious data): `docker compose -p asistenteia --project-directory <main folder> --profile cli -f <worktree>/docker-compose.yml -f <overrides up to compose.0019.override.yml> run --rm --no-deps cli approve-student --email <address>`. Never `docker compose start` or `up` (bootstrap resets the role passwords).

#### Plan: applying `0005` to the development database (prepared and executed on the local development database on 2026-11-12)

This plan was written before the operation and followed on 2026-11-12; it stays as the reproducible procedure for another database, and the headings that say *planned* are the original wording. The corrections found while executing it are listed after section 4. Applying it to any other database needs the owner's explicit authorisation. Section 1 describes the state **before** the operation.

**1. Read-only state before the operation (checked 2026-11-12)**

| Item | Observed |
|---|---|
| Migration chain | `0001` → `0002` → `0003` → `0004` → `0005` → `0006` → `0007` → `0008` → `0009` → `0010` → `0011` → `0012` → `0013` (single head); `0013` adds the account role `admin` to `user_role` (change `admin-role`; verified on disposable databases only; its downgrade refuses while an administrator account exists); `0012` adds `llm_usage_events` (change `llm-usage-metering`; verified on disposable databases only; apply it with `db-migrate` before switching the capability on); `0011` adds `student_subject_preferences` (change `student-learning-profile`; verified on disposable databases only; its grants come with `db-migrate`, and it must be applied before the code that unenrols a student, with the capability on or off); `0010` adds the two consent withdrawal columns of `users`; `0009` adds `document_topic_sets` and `document_topics`, applied to disposable databases only; `0008` adds the nullable `subjects.last_unenrolment_at` (change `activity-privacy-hardening`; the column grant `UPDATE (last_unenrolment_at)` to the application role comes with `python -m app.cli db-migrate`, which runs Alembic and then the grants, and is checked with `db-verify`; never by hand and never `alembic upgrade` alone; run it and a clean `db-verify` **before** the API of this version takes traffic, because without the grant a removal of an enrolment fails with 500 and rolls back as one unit); `0007` creates `conversations`, `messages` and `message_sources` with foreign keys and indexes for the RAG chat feature (the privileges are not in the migration: `db-grants` applies the matrix of `backend/app/db_privileges.py`); `0006` creates the least-privilege database roles; `0005` adds `documents.error_code` with `ck_documents_error_code_only_when_failed`, creates `ingestion_jobs` |
| Development database | `asistenteia`, revision `0004`; tables `users`, `subjects`, `enrollments`, `documents`, `document_chunks`, `alembic_version`; **0 rows** in every application table; 8 MB; no `ingestion_jobs` |
| Server | container `asistenteia-db-1` (project `asistenteia`), PostgreSQL 15.19, pgvector 0.8.7 (the pinned image `pgvector/pgvector:0.8.7-pg15`), data in the named volume `asistenteia_db_data`, 915 GB free; port published on `127.0.0.1:5442` only |
| Account | the application account is the bootstrap superuser of the image (can create objects; also what API and worker use, see TD-030) |
| Images | `asistenteia-backend:latest` and `asistenteia-worker:latest` were built on 2026-11-09 and **do not contain `0005`** (their `alembic/versions` stops at `0004`): they must be rebuilt before the migration can run in a container |
| Environment files | `backend/.env`, `backend/.env.worker`, `backend/.env.db` and `frontend/.env` exist and are git-ignored; the three backend files hold the expected variable names (values not recorded here); API and worker point at `db:5432`, the tests at `127.0.0.1:5442/asistenteia_test` |
| Models, migrations, code | `alembic check` on the isolated test database is part of the suite (`test_migrations_ingestion.py`: upgrade, downgrade, round trip, CHECKs and index predicate read from the catalog) and passed on `main` |
| Earlier backup | the dump taken before `0004` is outside the repository (`%USERPROFILE%\Backups\AsistenteIA\`); it is the owner's and must not be touched |

**2. Preconditions (planned)**
1. `main` is at the merged commit, `docker compose config -q` is valid, the three backend environment files exist with real values, and the owner has authorised the operation.
2. No uploads or jobs in flight: stop the API first (`docker compose stop backend`). At `0004` there is no queue, so the database holds no work to lose; the downgrade preflight above applies to any later downgrade.
3. Versions: `SELECT version()` reports PostgreSQL 15 and `SELECT extversion FROM pg_extension WHERE extname = 'vector'` reports `0.8.7`; free space is at least ten times the database size (the database is 8 MB).
4. Tag the current images so the previous state can be restored: `docker tag asistenteia-backend:latest asistenteia-backend:pre-0005` and the same for `asistenteia-worker`.

**3. Backup and restore test (planned)**
1. Dump inside the container, so no shell re-encodes the binary stream: `docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d asistenteia -Fc -f /tmp/asistenteia_pre_0005.dump'`.
2. Verify inside the container: `sha256sum /tmp/asistenteia_pre_0005.dump` and `pg_restore --list /tmp/asistenteia_pre_0005.dump` (the list must name the six tables, the `vector` extension and the `document_status` type).
3. Copy it out to a durable place outside the repository and outside temporary directories (`docker cp`), restrict its permissions to your user, and check that the SHA-256 of the copy equals the one inside the container.
4. Restore test in a disposable server, never in the development one: `docker run -d --name asistenteia-restore-check` with the same image `pgvector/pgvector:0.8.7-pg15`, data on `tmpfs`, a random password, no published port; copy the dump in, `CREATE DATABASE`, `CREATE EXTENSION vector` is part of the dump, `pg_restore -d`; then check `alembic_version` = `0004`, the table list, the row counts and `\dx`. Then rehearse the recovery on that restored copy: `alembic upgrade head` (`0004` → `0005`), the checks of step 4.4, `alembic downgrade 0004` (the tables must match the restored ones again) and `alembic upgrade head` once more. This validates the schema recovery on the real data shape, in isolation, before anything touches `asistenteia`. Remove only that container afterwards.
5. Keep the dump until the owner agrees to delete it.

**4. Apply (planned)**
1. `docker compose stop backend worker`.
2. `docker compose build backend worker`, **before** the upgrade: the current images only know `0004`, so `alembic upgrade head` in them would end successfully without doing anything and leave the database at `0004`. After the build, `docker compose run --rm --no-deps backend alembic heads` must report `0005 (head)`; if it does not, stop. (The worker image is 3.2 GB and downloads the model from its pinned revision; if the network fails, repeat; do not use `--no-cache` unless needed).
3. `docker compose run --rm --no-deps backend alembic upgrade head`; expected last line `Running upgrade 0004 -> 0005`. Alembic runs with the API settings (`load_settings`), so it needs `backend/.env`, not the worker file. PostgreSQL DDL is transactional: if the upgrade fails, nothing is applied. _(Historical: with the image of `database-least-privilege` this command is replaced by `python -m app.cli db-migrate`, and a direct `alembic upgrade` with the API settings is refused by design.)_
4. Verify: `alembic current` reports `0005 (head)`; `alembic check` reports no new upgrade operations; catalog queries find `ingestion_jobs`, `uq_ingestion_jobs_document_id`, `ck_ingestion_jobs_attempts_non_negative`, `ck_ingestion_jobs_lease_consistent`, `ix_ingestion_jobs_claimable` with its predicate `payload IS NOT NULL`, `documents.error_code` and its check; the application tables still have 0 rows.
5. Start `docker compose up -d backend worker` and wait for the worker to be `healthy` (the first beat takes up to the 120 s start period). **Start the worker only after the migration**: before it, the worker has no `ingestion_jobs` table to claim from.
6. Optional smoke test (needs its own authorisation because it writes data): create a teacher with the documented administrative command, upload a small text file, wait for `ready`, then delete the document and the test account.

**4b. Corrections found when it was executed**
- `docker compose run` does not accept `--no-build` (it uses the existing image and builds only if it is missing); `docker compose up` does.
- The images were built with `docker build -t asistenteia-backend:main-<sha> --target api backend` (and `--target worker`), and `:latest` was re-tagged afterwards, so the previous images stayed untouched and the switch is reversible with `:pre-0005`.
- The operations that use the worker image need at least 6 GB of free host memory when they start (the worker build dipped to about 3 GB); measure it just before.
- The host ports 8000 and 5173 may belong to another project: publish the API on a free port with a temporary override outside the repository, or do not start it.
- The upgrade took about 2 s and the worker was `healthy` about 15 s after it started.

**5. Recovery (planned)**
- *The upgrade fails or is interrupted:* nothing was applied; confirm `alembic current` is still `0004`, fix the cause and repeat.
- *`0005` is applied but not wanted yet, before any upload:* stop the API and the worker, run the downgrade preflight, then `alembic downgrade 0004`; the schema returns to `0004` exactly (round trip tested); start the previous images (`:pre-0005` tags).
- *Anything else, or doubt about the data:* stop API and worker, recreate the database and restore the verified dump (`DROP DATABASE`, `CREATE DATABASE`, `pg_restore`), then check `alembic current` = `0004`. The development database is empty today, so recreating it by `alembic upgrade 0004` is equivalent.

**5b. Rollback, downgrade and restore are three different operations**

| | PostgreSQL transaction rollback | `alembic downgrade 0004` | Restore from the backup |
|---|---|---|---|
| When it applies | only inside the failing `alembic upgrade` itself (one transaction); once the upgrade has committed it no longer exists | after `0005` is committed and is not wanted | after a serious problem, or when the data is in doubt |
| What it does | the database stays exactly as before the attempt; `alembic_version` stays `0004` | runs the migration's `downgrade`: drops `ingestion_jobs` and `documents.error_code` with its check | recreates the whole database from the dump |
| What can be lost | nothing | the jobs in flight and their bytes; `error_code` of failed documents (their fixed message stays); documents left `pending` or `processing` stay stuck (hence the preflight); data of `0004` is kept | everything written after the backup was taken (users, subjects, documents, chunks); the database is dropped first |
| Needs | nothing, it is automatic | API and worker stopped and the preflight passed | API and worker stopped, an explicit decision, a verified dump |
| Validated how | PostgreSQL transactional DDL; the upgrade has no non-transactional statement | `test_migrations_ingestion.py` (round trip) and the rehearsal of step 3.4 on a restored copy of the real backup | the restore test of step 3.4 |

The three are not interchangeable: a rollback cannot be used after the commit, a downgrade does not recover data that a failed upgrade or an operator mistake damaged, and a restore discards later work. Use the least destructive one that fits.

**6. Risk classification for the deployment decision** (the text of each risk stays in `technical-debt.md`)

| Class | Items |
|---|---|
| Needed before the migration operation | authorisation; rebuilt images; verified backup and restore test; API and worker stopped during the upgrade; migration before worker start |
| Blocks any deployment beyond the controlled MVP (public, untrusted uploaders, more than one API process) | TD-030 (one superuser account for API and worker, PDF child bounded but not a sandbox); TD-035 (upload limiter and slots in the memory of each API process); TD-034 (one worker, occupation up to about 55 s per pathological file, T-01 included, no fairness between subjects) |
| Accepted for the controlled MVP (local or course deployment, trusted teachers, one API process) | the three above, TD-029 (bytes in the table until terminal), TD-031 to TD-033 (fixture coverage of PDFs, no OCR, model validated on a small corpus) and TD-037 (time and shared-session sensitivity of some tests; CI only) |

Other points seen in the Docker review: the database, API and frontend ports are bound to `127.0.0.1`; only the worker has CPU and memory limits (4 CPUs, 2 GB) and a restart policy; the database, API and frontend have no limits and the database does not restart by itself; the API has no healthcheck; the API runs with `--reload` and a writable code mount, which is for development only; the worker code mount is read-only; the secrets are split per service and none is in an image or a versioned file. These are deployment topics, not blockers of the development migration.

Only `backend/app` is mounted into the backend container, so a **new migration file is not visible inside a running container**: rebuild it first (`docker compose up -d --build backend`) before running `alembic upgrade head` there, or run Alembic from the host with `DATABASE_URL` pointing to `127.0.0.1:5442` _(historical: after `database-least-privilege` use `db-migrate` with `MIGRATION_DATABASE_URL`; `db-migrate`, `db-migrate --downgrade` and `db-verify` also refuse to run unless the session is the migrator, before any statement)_. Running `alembic current` in the container shows which head it knows. Check for drift between models and migrations with `alembic check` (it must report no new operations).

### Administrative commands (teacher accounts and demo data)

Teacher accounts can only be created from the command line; no HTTP endpoint creates teachers or changes roles.

The commands run under the **CLI database role** (`asistente_cli`), with the credential in `backend/.env.cli` (copy `backend/.env.cli.example`; the password is `DB_CLI_PASSWORD` of `backend/.env.roles`). The API container never receives that file, and the API database role cannot insert a teacher or change a role (change `database-least-privilege`, group 8). The `cli` Compose service is in the profile `cli`, so a plain `up` never starts it; it waits for `migrate`. The older form `docker compose exec backend python -m app.cli ...` no longer works: the command needs `CLI_DATABASE_URL`, which only `backend/.env.cli` provides. `docker compose run --rm cli ...` starts the dependencies of the service (`bootstrap` and `migrate`) first; add `--no-deps` to skip them once the roles exist.

```bash
# Interactive hidden prompt (asks twice). The password is never accepted as an argument.
docker compose run --rm cli create-teacher --email teacher@example.com --name "Ana Teacher"
# Non-interactive: first line of standard input
printf '%s\n' "$TEACHER_PASSWORD" | docker compose run --rm -T cli create-teacher --email teacher@example.com --password-stdin

# Demo accounts: one teacher and one student, no subjects. Development and test only.
# Set the four SEED_* variables first (in backend/.env.cli or with `docker compose run --rm -e ...`).
# APP_ENV is not read from any API file and defaults to production, where the seed is refused:
# pass `-e APP_ENV=development` (or `test`) explicitly.
docker compose run --rm -e APP_ENV=development cli seed
```

**Operator log** (change `operator-audit-and-cli-guard`). Every command that writes, and every refused command, prints one line on standard error: the time, `operator command=<name>`, the account `id` or a `count` when there is one, and `result=ok`, `refused` (arguments, configuration or a rule rejected it and nothing changed) or `failed` (it did not complete, or a database command reported drift or findings; for a database command something may already have changed). A command prints one such line. For an account or usage command, `ok` stands once the change is committed even if printing the result then fails; a database command that fails while printing its report is logged `failed`. A killed process (not Ctrl-C) prints none. It never carries an email, a password, a secret or a database URL; standard output is unchanged. The line is **not persistent**: a `run --rm` container takes its logs with it, so keep the output if you need it: with `docker compose run -T` the line is on standard error (`2>>operator.log`); from an interactive terminal without `-T`, Compose merges it into standard output. Statements sent straight to the database with the CLI credential leave no line: the database records them (below).

**Operator audit and account guard** (change `operator-audit-and-cli-guard`, migration `0016`; see `data-model.md`). The database records every committed write of the CLI role in `operator_audit_events` and refuses it any change of a teacher or student account, and any step back of the token version or of the second factor. No command reads the records; read them as the migrator, for example:

```bash
docker compose exec db psql -U asistente -d asistenteia -c "SET ROLE asistente_migrator" -c "SELECT occurred_at, db_role, operation, account_id, account_role, changed_columns, row_count FROM operator_audit_events ORDER BY occurred_at DESC LIMIT 50"
# Required at least every 7 days (by hand unless the scheduled task below is registered):
docker compose run --rm --no-deps migrate python -m app.cli db-audit-purge
```

**Scheduled audit purge** (change `scheduled-audit-purge`; Windows, the machine that runs the database). Nothing is scheduled until an operator registers it. The task checks daily and at sign-in, and purges when 7 days have passed since its last success, as a one-off `migrate` container with `--no-deps`; it starts no other service and builds nothing. Register from `backend/ops/`, giving Compose files of a checkout that does not move (add the local overrides in the order used for `compose` commands) and the folder that holds `backend/.env.migrate`:

```powershell
# Shows what it would install and changes nothing; add -Register to install it, -Unregister to remove the task.
.\register-audit-purge-task.ps1 -ProjectDirectory <folder> -ComposeFile <docker-compose.yml>,<override.yml> -PythonPath (uv python find --system 3.12)
```

The runner and its `config.json` are copied to `%LOCALAPPDATA%\AsistenteIA\audit-purge`; register again after changing the runner, the Compose files or the Python installation. Evidence of each run is the `purge_audit` record in the database and `purge.log` in that folder; **no repository change is needed per run**. `python audit_purge_runner.py --config config.json --status` reports the last success and exits `2` when overdue (`--force` purges now). A failed attempt shows a desktop notification, exits `1`, and is retried at the next check; the log holds a fixed reason (`docker-unavailable`, `compose-invalid`, `database-not-running`, `image-missing`, `command-failed`, `timeout`, `timeout-cleanup-failed` when its container may still exist, `state-not-written`, `config-invalid`), never command output. Nothing runs while no user is signed in or Docker Desktop is stopped.

**Upgrading to `0016`** (needs the owner's authorisation on any persistent database, with the preconditions of the dangerous operations above): verified backup and a rehearsal on a disposable restore; stop `backend`, `worker` and the CLI; `db-migrate` (it creates the table and installs the guards with the grants; if it reports that the grants failed, the database is at `0016` without guards: close the open write and run `db-grants` before starting anything); `db-verify` without findings; restart without `bootstrap`. `db-adopt --rollback` keeps the guards: the three functions go to the administrator with the tables, the two audit ones then run with that role's rights, and a later `db-adopt` gives them back to the migrator. A database migrated with plain Alembic has the table and **no guards**: run `db-grants`. `db-grants` (and so `db-migrate`, which Compose runs on every `up`) waits up to 10 s for open writes to `users` and fails if one stays open. **Downgrading `0016` deletes every audit record** and removes the guards; it needs the owner's authorisation and a backup. To go back to earlier code, run the downgrade first with the new image (the earlier `db-verify` reports the new table and triggers, and the earlier `db-migrate` does not know the revision).

**Students eligible for teacher metrics** (change `activity-student-eligibility`, migration `0019`; the rules are only in OpenSpec: `openspec/changes/archive/2026-12-18-activity-student-eligibility/`, then `openspec/specs/metrics-student-eligibility/`). A teacher's aggregates (activity metrics, topic ranking, learning signals) count only the students the operator approved, and only their activity from the approval; the one exception is `enrolled_students`, which counts every enrolled student so that it cannot reveal which accounts are approved. Nothing is approved by default, so with the switches on every figure stays withheld until at least five students are approved. Only the operator command line writes it; nothing is reachable over HTTP. Fictitious data only: approving real students needs R-D10, TD-003 and TD-072 closed first. The owner's local stack runs `0019` since 2026-12-18 (see "State after the upgrade to `0019`"); its `cli` image was rebuilt the same day and has `approve-student` and `revoke-student` (see "CLI image `0019`"); nobody is approved.

| Command | Effect |
|---|---|
| `approve-student --email <email>` or `--emails-stdin` | approves an existing `student` account; a batch is read from standard input, one email per line, at most 500, all or nothing; an approved account is not changed again |
| `revoke-student --email <email>` or `--emails-stdin` | removes the approval; the student contributes to no figure afterwards, past weeks included |

Anything that is not a student account (unknown email, teacher, administrator) gets the same refusal, and a batch names the line numbers that were refused, never an email. The output, the operator log line and `operator_audit_events` (operations `eligibility_add` and `eligibility_del`) hold counts and ids only. To prepare fictitious accounts for a check: `printf '%s\n' a@example.com b@example.com ... | docker compose run --rm -T cli approve-student --emails-stdin`. **Upgrading to `0019`** needs the owner's authorisation on any persistent database, like the earlier windows (verified backup, rehearsal on a disposable restore, then `db-migrate`, which creates the table and installs its audit trigger and grants); a rollback of the code alone, with the table present, counts every account again and reopens F8, so roll back the schema together with the code or keep the switches off.

**Administrator accounts** (change `admin-role`) are created only with `create-admin`, with the same options and input rules as `create-teacher`; there is no default account and `seed` creates none. An administrator reaches only its own account and an empty start page: no subject, document or conversation. It can delete its account with `DELETE /api/v1/users/me` and its password; the downgrade of migration `0013` refuses while any exists. Recovery and removal need no SQL (change `admin-security`, migration `0014`). Each command takes `--email`, accepts only an account with role `admin` and gives one and the same refusal (exit 1, nothing changed) for a missing account and for an account of another role; none prints a password, a hash or a token:

| Command | Effect |
|---|---|
| `admin-reset-password --email <email> [--password-stdin]` | new Argon2id hash (same length rule as `create-admin`) and every token refused |
| `admin-disable --email <email>` | `disabled_at` set (reversible), every token refused, sign-in refused with the generic 401; idempotent |
| `admin-enable --email <email>` | `disabled_at` cleared; tokens issued before the disabling stay refused |
| `admin-revoke-sessions --email <email>` | every token refused and a lock of the second factor cleared; nothing else changes |
| `admin-mfa-enroll --email <email>` | derives the factor of a not-enrolled administrator and prints the `otpauth://` URI and the Base32 secret **once** (needs `MFA_MASTER_KEY` in `.env.cli`, the same value as the API's); refuses an enrolled one |
| `admin-mfa-reset --email <email>` | unenrols the administrator: earlier codes stop working, every token is refused, the lock is cleared; sign-in is refused until it is enrolled again |

Order for a lost or compromised administrator: `admin-disable`, investigate, `admin-reset-password`, `admin-enable`. If no administrator can be recovered, `create-admin` creates another one. Signing out (`POST /api/v1/auth/logout`, any role) revokes every token of the caller. Migration `0014` is applied by `db-migrate` like any other: a database that is not migrated refuses the new code at the first request that reads the columns, so upgrade the database first (backup and rehearsal, as for `0013`). Downgrading migration `0014` drops the version counters, so after a downgrade and a new upgrade the versions restart at zero and a token revoked before could be accepted again until it expires: rotate `JWT_SECRET` (which ends every session) if that matters in the moment. **Second factor** (change `admin-security`, PR-2, migration `0015`). An administrator signs in with the password, receives a challenge (`MFA_CHALLENGE_EXPIRE_SECONDS`, 300 s) and exchanges it with the six-digit code of an authenticator app at `POST /auth/mfa/verify` for a token that lasts `ADMIN_JWT_EXPIRE_MINUTES` (15). Enrolment: set `MFA_MASTER_KEY` (a random value of at least 32 bytes, different from `JWT_SECRET`) in the API's `.env` and in `backend/.env.cli`, create the administrator with `create-admin`, run `admin-mfa-enroll`, scan or type the secret **while it is on screen** and clear the terminal history; the command shows it only that once. An administrator that is not enrolled, or an API without `MFA_MASTER_KEY`, cannot sign in (the generic 401). Failed codes are counted per account in the database: after `MFA_MAX_FAILURES` (5) in a row the account is refused for `MFA_LOCK_MINUTES` (15) even with the right code; `admin-revoke-sessions` clears the lock. Lost authenticator: `admin-mfa-reset` then `admin-mfa-enroll`. **Changing or losing `MFA_MASTER_KEY` invalidates every enrolment**: reset and enrol each administrator again. The code depends on the clock: keep the host synchronised (NTP); one 30-second step of drift each way is accepted. Upgrade the database to `0015` with `db-migrate` before the code that needs it, as for `0014`; the token of an administrator issued before this change has no `amr` and is refused, so administrators sign in again.

> **Administrators in a real deployment.** TD-097 (no second factor) was closed on 2026-12-12 by change `admin-security` (PR #82, #83 and #84), so this guide no longer forbids creating administrators. Two entries stay open and are **not accepted here**: TD-100 (limits of the CLI role guard and audit; on a database without migration `0016` the role is row-unrestricted and leaves no audit) and TD-101 (limits of the second factor: phishable code, one master key, no recovery codes, lock-out); accepting them for a given deployment is the owner's decision. No setting or code stops `create-admin` when `APP_ENV=production`, and none checks the prerequisites, which are a procedure: the database at `0015`, `MFA_MASTER_KEY` set in the API's `.env` and in `backend/.env.cli`, and `admin-mfa-enroll` run straight after `create-admin`. Without them the administrator cannot sign in.

```bash
docker compose run --rm cli create-admin --email admin@example.com --name "Admin"
```

- Passwords are 10-128 characters. Emails must be ASCII (lowercased; write internationalised domains in punycode, for example `user@xn--bcher-kva.com`). An existing email is never modified or promoted (non-zero exit).
- `seed` is idempotent (existing accounts are skipped), has no built-in credentials, prints no passwords, and refuses to run when `APP_ENV=production`.

### MVP local test circuit (fictitious data only)

The MVP is run by its developer with fictitious users, documents and data only. The privacy policy is an internal draft (TD-003, TD-063, TD-064): never use real students, real documents or personal data. Gemini is called for real only from this local stack, with the free-tier key in `backend/.env` (`GOOGLE_API_KEY`; the default model is `gemini-3.1-flash-lite`).

**What the interface offers today** (`http://localhost:5173`): register and sign in, the draft policy at `/privacy`, the consent screen that holds a student until the policy is accepted, the list of subjects, and for a teacher creating a subject, uploading documents (PDF, `.txt`, `.md`; fictitious material only), following their processing status and enrolling or removing registered students by e-mail on the subject page (`teacher-material-ui`, `teacher-enrollment-ui`). A student also has the chat of each subject at `/subjects/{id}/chat` (questions with their sources, history, deleting a conversation or the whole history; `student-chat-ui`), so the whole circuit can be tried in the interface. The API documentation is still useful for anything the screens do not cover: use the API documentation at `http://127.0.0.1:8000/docs` (sign in with `POST /auth/login`, then `Authorize` with the access token).

1. **Teacher:** create it from the command line (section above), then `POST /auth/login`.
2. **Subject:** in the interface, the form on the teacher's subject list (or `POST /subjects` with `{"name": "...", "description": "..."}`).
3. **Document:** in the interface, open the subject and use the upload form; the status goes from pending to ready by itself (or `POST /subjects/{subject_id}/documents`, multipart field `file`, answers 202; poll `GET /subjects/{subject_id}/documents` until `status` is `ready`; `failed` carries an error code).
4. **Student:** register at `/register` (or `POST /auth/register`) with a fictitious email; sign in at `/login`, tick the box on the consent screen. The teacher enrols the student on the subject page, section "Estudiantes inscritos" (the student account must exist: register first), or with `POST /subjects/{subject_id}/enrollments` and `{"student_email": "..."}`.
5. **Ask:** in the interface, open the subject from the student's list ("Preguntar sobre ..."), write a question and send it; the conversation list is labelled by the start of its first question. When the provider fails, the API sends at most `CHAT_LLM_MAX_ATTEMPTS` requests (2 by default) and waits at most `CHAT_LLM_TIMEOUT_SECONDS` before answering 502. With the API: `POST /chat` with `{"subject_id": "...", "message": "..."}`; repeat with the returned `conversation_id` to continue the conversation. Each answer carries its `sources` (file name, page when the format has pages, rank, snippet). A question without relevant material answers `no_material` without calling Gemini.
6. **History:** `GET /conversations` and `GET /conversations/{id}/messages` (answers keep their sources); `DELETE /conversations/{id}` and `DELETE /users/me/conversations` erase them.

Checked on 2026-11-18 against the running stack with Gemini: 34 of 34 checks of the circuit above (including the authorization negatives, unenrolment and re-enrolment, and deletion) passed. The script is not part of the repository.

**Limits of the MVP to know when testing:** chat is limited to 20 requests per minute per client by default (`CHAT_RATE_LIMIT`) and account deletion to 5 attempts per minute per account (`ACCOUNT_DELETE_RATE_LIMIT`); the teacher activity route (`GET /subjects/{id}/activity`) answers 404 unless `TEACHER_ACTIVITY_ENABLED=true`, which a real installation must not set before the privacy text, the legal review and the consent version are in place (TD-069); retrieval uses only the current message, so an elliptic follow-up such as "and in the dark phase?" answers `no_material`; the citation markers of the model are not guaranteed (TD-062); `gemini-2.5-flash` and `gemini-2.5-flash-lite` answer 404 for new keys and a high-demand 503 shows as `LLM_UNAVAILABLE`; an account can be deleted through the API with its password (`DELETE /users/me`; a teacher who owns subjects gets 409, see TD-085); `docker compose up --build` is needed to run the current code in `worker`.

### Login and registration rate limiting: limitations

`POST /api/v1/auth/login` (`LOGIN_RATE_LIMIT`, default 10/minute) and `POST /api/v1/auth/register` (`REGISTER_RATE_LIMIT`, default 5/minute) are limited per client address, with independent counters, and answer 429 with `Retry-After`. The counters live in the memory of each backend process: they reset on restart, are not shared between workers or instances, and a distributed attack on one account from many addresses (including rotation inside an IPv6 prefix) is not covered. The address is the connection peer. The application never reads `X-Forwarded-For`, `Forwarded` or `X-Real-IP`, and the project starts Uvicorn with **`--no-proxy-headers`** (Dockerfile and compose): by default Uvicorn trusts loopback and rewrites the client address from `X-Forwarded-For`, which lets a client behind a same-host proxy, tunnel or sidecar that forwards the header unchanged rotate its address and bypass both limits. Consequently, behind a reverse proxy all clients share the proxy's address (one bucket) until you deliberately enable proxy headers with an explicit `--forwarded-allow-ips` list **and** a proxy that overwrites (not appends) `X-Forwarded-For`. When running Uvicorn by hand on the host, pass `--no-proxy-headers` too. A shared store (for example Redis) is a later hardening step. Unexpected exceptions are answered by an outermost middleware that logs only the exception type, method and path (no traceback or request data reaches the server log), SQL parameters are hidden in database error text, and an unreachable database returns 503 `SERVICE_UNAVAILABLE` on every endpoint. Tokens cannot be revoked before they expire (default 60 minutes); the user and role are re-read from the database on every request.

Create migrations with `alembic revision --autogenerate -m "describe change"` and **review** the generated file; every migration needs a working `downgrade`.

### Test database isolation

Tests that run migrations or destructive cleanup use `TEST_DATABASE_URL` only (from `backend/.env.test`, with `backend/.env` still supplying the application `DATABASE_URL` that the guard compares with; if that one is missing the tests abort, they never skip the comparison). Roles created by tests carry the reserved prefix `tstrole_` (`tests/role_support.py`), which no real role can match, and leftovers are swept by prefix only. A guard (`app/core/db_safety.py`) runs before any such connection and refuses to continue unless the database name ends in `_test`, differs from the database in `DATABASE_URL`, and `APP_ENV` is not `production`. If `TEST_DATABASE_URL` is missing, integration tests abort before connecting. Use `127.0.0.1` (not `localhost`) in URLs from the host: `localhost` may resolve to IPv6 first and the port is published on IPv4 only.

## Model usage metering

Change `llm-usage-metering`, **off by default**. With `LLM_USAGE_METERING_ENABLED=true` in the API settings, each model call of the chat writes one row to `llm_usage_events` (see `data-model.md`): outcome, latency, HTTP attempts and the tokens the provider reported; no content and no identity. A failure to write is logged as `llm usage not recorded` and the answer is unaffected. Apply migration `0012` and its grants with `db-migrate` first.

Reading and purging use the command-line role, with their settings in `backend/.env.cli`:

```bash
docker compose run --rm cli llm-usage-report            # totals per day and model, last 30 days (--days N)
docker compose run --rm cli llm-usage-purge             # delete rows older than LLM_USAGE_RETENTION_DAYS (90)
```

`llm-usage-report` exits with code **3** when `LLM_USAGE_DAILY_ATTEMPTS_LIMIT` (provider requests of the current UTC day) or `LLM_USAGE_MONTHLY_COST_LIMIT_USD` is passed, and also when a cost limit is set but cannot be checked because a model of the month has no configured price; it never blocks the chat, and nothing runs it by itself. Costs are **estimates** from `LLM_USAGE_PRICES` (USD per million tokens, per model): a model without a price shows `unknown`, calls without token figures are counted apart and cached tokens are priced as ordinary input. The provider's console is the authority on quota and billing.

### Usage dashboard

Change `llm-usage-dashboard`, **off by default**, for an account with the role `admin` (screen `/admin/usage`, operation `GET /api/v1/admin/llm-usage`). It shows the same figures as the report, aggregated by UTC day and model, with the state of the two limits; it never blocks the chat. To use it in a **disposable environment with fictitious data**:

1. Apply the grant with `db-migrate` (no schema change) and check with `db-verify`.
2. In `backend/.env`: `LLM_USAGE_DASHBOARD_ENABLED=true`, with `LLM_USAGE_RETENTION_DAYS`, the two limits and `LLM_USAGE_PRICES` **equal to those of `backend/.env.cli`**; nothing checks that they agree. An invalid price list stops the API at start while the dashboard is on.
3. In `frontend/.env`: `VITE_LLM_USAGE_DASHBOARD_ENABLED=true`. It only shows the screen and its link; the role and the backend setting decide.

Rows appear only while `LLM_USAGE_METERING_ENABLED=true`; with it off the screen says so and no limit is shown as respected. Leave the optional variables commented rather than empty: an empty or invalid number stops the API even with the dashboard off. The screen shows a limit as respected only when the recorded calls suffice to check it: one call of today without attempt count, or one call of the month without price or without tokens that have a price above zero (usual after a timeout or a provider error), makes the state "cannot be checked" unless the known consumption already passes the limit. The report command keeps comparing the known figures as a lower bound, so its exit code can differ. A month with metering switched on partway, or with rows already purged, is also a lower bound that the screen does not detect. No administrator is to be enabled in production before TD-097 is evaluated. To roll back, switch both settings off; reverting the code and running `db-grants` also removes the read grant.

### AI quality screen

Change `ai-quality-dashboard`, **off by default**, for an account with the role `admin` (screen `/admin/quality`, operations `GET /api/v1/admin/rag-quality/runs`, `/runs/{run_id}` and `/comparison`). It reads the result files in `backend/app/quality_data/`: no database table, no migration, no model call and no way to run an evaluation. Switch on with `AI_QUALITY_DASHBOARD_ENABLED=true` in `backend/.env` and `VITE_AI_QUALITY_DASHBOARD_ENABLED=true` in `frontend/.env`.

To add an evaluation run, in a reviewed pull request. Runs of one engine are compared, and share a history, only when engine version, judge model, golden set, references, metric settings and endpoint are equal; otherwise the screen shows them as separate series.

1. Copy its `quality-results/1` file, unchanged, into `backend/app/quality_data/` (plain lowercase name ending in `.json`, at most 2 MB). The file must come from the fictitious golden set and hold no text of a case.
2. Add it to `index.json` with `baseline` and, only when the evidence of the run states them, `presentation` (`decision`, `retries`, `controls`, `label_agreement`). `baseline` marks the one reference run of its comparability series; with none, or two, the series has no reference. `calibrations` holds, per series and metric, `noise`, `mean_drop_threshold` and the `run_ids` of at least three measurement runs; it is empty, so no run can read as satisfactory. The first entry needs its measurement runs archived and a test that derives its figures (change `rag-regression-detection`).
3. If cases could not have their errors classified, list them in `presentation.not_classified`; otherwise the screen reads «Ninguno» for them. Update the footer text of the screen (`strings.quality.summary.footer`), which names the two shipped evaluations.
4. Run `tests/unit/test_quality_data.py`, `test_rag_quality_repository.py` and `test_rag_quality_service.py`, and add the archived source of the run to `SOURCES` and `TRACES`, a test that derives each of its `presentation` values and their names to `DERIVED`: the suite fails for a run or a value missing there, for a calibration entry and for a second baseline of a series. `test_the_manifest_lists_exactly_the_two_archived_runs` names the shipped set and is updated with it. Mark `baseline` on one run per series.

A file that cannot be read is left out, counted on screen and logged by position and error type only.

## Practice questions

Change `practice-question-bank`, **off by default**, for a teacher: questions generated from one ready document (or one of its topics), reviewed and published by the teacher. Students see them only with the second switch of the next section. **Fictitious data only**: with `LLM_BACKEND=gemini`, fragments of the material are sent to the provider. To try it in a disposable environment:

1. Apply migration `0017` and its grants with `db-migrate` (check with `db-verify`). **The migration and grants are a precondition of deploying this code, with the capability on or off**: the usage record of every chat call writes the new `purpose` column.
2. In `backend/.env`: `PRACTICE_QUESTIONS_ENABLED=true` (and `PRACTICE_GENERATION_RATE_LIMIT`, per teacher account, default `5/minute`).
3. In `frontend/.env`: `VITE_PRACTICE_QUESTIONS_ENABLED=true`. Each ready document of a subject then has a link to its questions.

The model, its timeout and attempts are those of the chat (`CHAT_LLM_*`). `LLM_BACKEND=fake` returns fixed questions, so a second generation on the same document reports them as duplicates and adds none. With Gemini the answer is asked for as JSON of a fixed shape (change `practice-question-output-hardening`, **not yet verified with the real model**); an answer that repeats the instructions is refused (`502`, and the log line `practice answer repeats the instructions`). The downgrade of `0017` deletes every question: on a database with data it needs the owner's authorisation.

### Practice by students

Change `student-practice-questions`, **off by default**: an enrolled student practises with the published questions of a subject (screens `/subjects/{id}/practice`). No model call, no migration and no new grant beyond `0017`. To try it in a **disposable environment with fictitious data**, with the previous steps done:

1. In `backend/.env`: `STUDENT_PRACTICE_ENABLED=true` (it has no effect without `PRACTICE_QUESTIONS_ENABLED=true`).
2. In `frontend/.env`: `VITE_STUDENT_PRACTICE_ENABLED=true` (and `VITE_PRACTICE_QUESTIONS_ENABLED=true`).

The student needs the current privacy-policy consent (`403 CONSENT_REQUIRED` otherwise). Answers are checked in the browser: there is no route that receives them and nothing is stored. The correct option travels with each question, so it can be seen with the browser tools; this is practice without a grade. **Do not switch it on for real students:** the quality of the questions is still NO-GO (TD-104). To roll back, switch both student settings off.

### Saved practice (history and results)

Change `practice-assessment`, **off by default**: a student may save a practice and see, compare and delete their history (screens `/subjects/{id}/practice-history`). No model call. To try it in a **disposable environment with fictitious data**, with the two previous steps done:

1. Apply migration `0018` and its grants with `db-migrate` (check with `db-verify`). **The migration and grants are a precondition of deploying this code, with the capability on or off**: the deletion of a saved practice works with the switches off, and it needs the tables.
2. In `backend/.env`: `PRACTICE_HISTORY_ENABLED=true` (it has no effect without the two practice switches). `PRACTICE_SAVE_RATE_LIMIT` (default `20/minute`) limits saving per student, per process.
3. In `frontend/.env`: `VITE_PRACTICE_HISTORY_ENABLED=true`.

**The privacy-policy version is now `2026-12-v1`**: after updating, every student has to accept it again before chatting or practising, whether the capability is on or not. A `PRIVACY_POLICY_VERSION` set in `backend/.env` overrides the default and must be changed there too.

To roll back, switch `PRACTICE_HISTORY_ENABLED` off: nothing new is stored and students can still delete. The downgrade of `0018` **deletes every saved practice**: on a database with data it needs the owner's authorisation. After restoring a backup, repeat the deletions made since it was taken, from the log lines of the deletions (identifiers only). **Do not switch it on for real students** (TD-064, TD-104, TD-106).

### Progress of the saved practice (evolution, coverage, overview)

Change `student-learning-progress`, **off by default**: a student reads the evolution of their saved practice per document, how many of its published questions they have answered at their current revision, and an overview of their subjects (screens `/practice-overview` and `/subjects/{id}/practice-evolution/{document_id}`). **Nothing is stored and there is no migration**: every figure is derived on reading from the attempts of `practice-assessment`. No model call. To try it in a **disposable environment with fictitious data**, with the three previous capabilities on:

1. In `backend/.env`: `LEARNING_PROGRESS_ENABLED=true` (it has no effect without the three practice switches; the routes answer `404`).
2. In `frontend/.env`: `VITE_LEARNING_PROGRESS_ENABLED=true`.

**The privacy-policy version became `2026-12-v2` with this change (it is now `2026-12-v3`, see the next section)**: its text names the evolution, the coverage and the overview as uses of the saved practice, so after updating every student has to accept it again, whether the capability is on or not (the draft text awaits the owner's approval and has no legal review). A `PRIVACY_POLICY_VERSION` set in `backend/.env` overrides the default and must be changed there too.

Measured at the documented maximum (disposable database, one student, 20 subjects x 10 documents x 50 attempts x 100 answers = 1 000 000 stored answers): evolution of one document 19 ms (median of 7), overview page of 20 subjects 584 ms, of one subject 64 ms. To roll back, switch `LEARNING_PROGRESS_ENABLED` off: nothing was written, nothing to revert. **Do not switch it on for real students** (TD-064, TD-104, TD-106, TD-110).

### What to practise next (suggestions by fixed rules)

Change `adaptive-learning-recommendations`, **off by default**: in the saved-practice page of a subject (`/subjects/{id}/practice-history`) a student reads up to 5 suggestions of what to practise next, each with the rule that produced it and its figures, derived on reading from their own saved practice and the published questions. **Nothing is stored, there is no migration and no model is called**: nothing is sent to a provider. The rules are `reinforce` and `look` (the topic thresholds of the cumulative figures, counting only answers to questions published when the list is read), `continue` (a practised document with published questions not answered at their current revision) and `start` (a document with published questions and no saved attempt); with no saved attempt there is no suggestion. To try it in a **disposable environment with fictitious data**, with the four previous capabilities on:

1. In `backend/.env`: `ADAPTIVE_RECOMMENDATIONS_ENABLED=true` (it has no effect without the four earlier switches; the route answers `404`).
2. In `frontend/.env`: `VITE_ADAPTIVE_RECOMMENDATIONS_ENABLED=true`.

**The privacy-policy version is now `2026-12-v3`**: its text names the suggestions as a use of the saved practice, so after updating every student has to accept it again, whether the capability is on or not (the wording was approved by the owner as a functional approval, not a legal opinion; it has no legal review). A `PRIVACY_POLICY_VERSION` set in `backend/.env` overrides the default and must be changed there too.

Measured on a disposable database (one student, 1 200 000 stored answers behind it; `openspec/changes/archive/2026-12-16-adaptive-learning-recommendations/reports/2026-12-16-worst-case-measurement.txt`): the recommendations of a subject of 10 documents (50 attempts of 100 answers each, 1 000 000 answers behind it) took 118 ms (median of 7), of a heavy subject of 50 documents (200 000 answers of its own) 224 ms, with 5 statements and no index added. After the reading joined the published questions (same script and seed, `2026-12-16-worst-case-after-fix.txt`) the medians were 102 ms and 187 ms. To roll back, switch `ADAPTIVE_RECOMMENDATIONS_ENABLED` off: nothing was written, nothing to revert. **Do not switch it on for real students** (TD-064, TD-104, TD-106, TD-110, TD-111).

## Verifying and activating the optional functionalities

Change `experimental-activation-verification` (stage A, fictitious data only). The twelve optional functionalities are switched off by default; this section says how they depend on each other, how they were verified on a disposable stack and how to roll back. Stage B (activation on the owner's local stack) is a separate step that needs its own authorisation.

### Switches and dependencies

| # | Functionality | Backend switch | Frontend `VITE_` | Needs |
|---|---|---|---|---|
| 1 | Teacher activity | `TEACHER_ACTIVITY_ENABLED` | `VITE_TEACHER_ACTIVITY_ENABLED` | students approved by the operator (`approve-student`) |
| 2 | Topics and ranking | `TEACHER_TOPICS_ENABLED` | `VITE_TEACHER_TOPICS_ENABLED` | 1 |
| 3 | Learning signals | `TEACHER_SIGNALS_ENABLED` | `VITE_TEACHER_SIGNALS_ENABLED` | 1, 2 |
| 4 | Teacher suggestions | none (browser only) | `VITE_TEACHER_RECOMMENDATIONS_ENABLED` | 2, 3 |
| 5 | Explanation preferences | `STUDENT_PREFERENCES_ENABLED` | `VITE_STUDENT_PREFERENCES_ENABLED` | |
| 6 | Practice questions (teacher) | `PRACTICE_QUESTIONS_ENABLED` | `VITE_PRACTICE_QUESTIONS_ENABLED` | |
| 7 | Student practice | `STUDENT_PRACTICE_ENABLED` | `VITE_STUDENT_PRACTICE_ENABLED` | 6 |
| 8 | Saved practice | `PRACTICE_HISTORY_ENABLED` | `VITE_PRACTICE_HISTORY_ENABLED` | 6, 7 |
| 9 | Learning progress | `LEARNING_PROGRESS_ENABLED` | `VITE_LEARNING_PROGRESS_ENABLED` | 6, 7, 8 |
| 10 | Adaptive recommendations | `ADAPTIVE_RECOMMENDATIONS_ENABLED` | `VITE_ADAPTIVE_RECOMMENDATIONS_ENABLED` | 6, 7, 8, 9 |
| 11 | Usage metering | `LLM_USAGE_METERING_ENABLED` | none | |
| 12 | Usage dashboard | `LLM_USAGE_DASHBOARD_ENABLED` | `VITE_LLM_USAGE_DASHBOARD_ENABLED` | an `admin` account with MFA; it shows rows only if 11 is on |
| 13 | AI quality screen | `AI_QUALITY_DASHBOARD_ENABLED` | `VITE_AI_QUALITY_DASHBOARD_ENABLED` | an `admin` account with MFA |

A route whose switch is off answers `404` to its authorised role; a student gets `403` and an anonymous caller `401` on the teacher routes whatever the switch. Deleting one's own data (preferences, saved practice) keeps working with the switches off.

### What the aggregates need

- The activity window is whole ended weeks (Monday to Sunday, UTC), at most 12, and a week counts as ended one hour after its Sunday. Questions asked this week appear only from the next one.
- Only students the operator approved count (`python -m app.cli approve-student --emails-stdin`, `revoke-student`), and only what they did from the approval onwards. `enrolled_students` does not depend on the approval.
- Every figure needs at least 5 students (`MINIMUM_GROUP`); signals need 5 with a signal and 5 without in the same topic.
- Synthetic activity therefore cannot be produced "live": the verification moved `messages.created_at`, `conversations.created_at` and `student_metrics_eligibility.approved_at` back by the same number of days on a **disposable** database. Never do this on a database that holds anything else.

### Rollback

Rehearsed in stage A (scripts in `openspec/changes/archive/2026-12-20-experimental-activation-verification/reports/evidence/stage-b/`, checksums beside them; the owner's own compose file was not used): activation uses an override file outside the repository that sets the backend and `VITE_` variables of the next switch; the two containers are recreated with `docker compose ... up -d --no-deps --no-build backend frontend`. No `.env` file is edited. The rollback is the same command without the override: every switch returns to off, nothing is deleted (the rows stay and are served again when the switch is turned back on), and the revision and the data fingerprints do not change. Never run `docker compose start` or `up` without `--no-deps` on a stack with data: the bootstrap resets the database role passwords.

### What the verification proved and what it did not

It ran on a disposable stack (own network, temporary database, substitute language model and embedder, no key and no outbound call, `APP_ENV=test`) with synthetic accounts under `@eav.example.com`. It exercised the routes of the twelve functionalities (success, denied roles, invalid input, rollback; see the curl table and the suites of the change) and the committed Playwright specs `*.real-backend.spec.ts` against it.

It did **not** prove: the quality of real model answers or of generated questions (TD-104), real rate limits (they were raised on the disposable stack), the Gemini quota or cost, the behaviour with real students (open R-D10, TD-003, TD-063, TD-064, TD-069 to TD-072, TD-114), or that the privacy-policy wording `2026-12-v3` is approved. `docs/api-spec.yml` and `docs/data-model.md` are unchanged by this change.

## Document ingestion: worker, model and limits

Uploads (`POST /api/v1/subjects/{id}/documents`) store the file and a job in PostgreSQL and answer `202`; the **worker** (`python -m app.worker`, Compose service `worker`, image target `worker`) extracts text, chunks it, embeds it with the real model and writes the chunks. The API also loads the embedding model at startup for RAG queries (`POST /chat`). Follow the progress by listing the documents of the subject (`status`: `pending`, `processing`, `ready`, `failed`; a failed document has `error_code` and `error_message`).

- **Start / stop:** `docker compose up -d --build worker` starts it (it waits for a healthy `db`); `docker compose logs worker` shows its log (job and document ids and failure codes only; never file names or text). `docker compose stop worker` is safe: its lease expires and another worker takes the job.
- **Restart and health:** the `worker` service has `restart: unless-stopped` and a healthcheck (`python -m app.worker_health`, every 30 s, 120 s start period for the model). The worker writes `/tmp/ingestion-worker.health` every 10 s **only while it makes progress**: the gap since its last finished step is under 120 s, or the step in progress is still inside the job deadline plus 120 s (a long inference is not a false positive). If neither holds, the worker ends itself with exit code **3** (`ingestion worker stalled` in the log) and the restart policy starts a new one; a healthcheck alone would not restart anything. An abnormal end (a crash or an out-of-memory kill) is restarted by the same policy, and the job is recovered by its lease like any other (attempt 2, no duplicate chunks). `docker compose ps` shows `healthy` or `starting`. Docker does **not** restart a container you stopped or killed by hand (`docker stop`, `docker kill`): start it again with `docker compose up -d worker`. A worker that refuses to start (exit code 2: bad model path, unsupported platform, invalid configuration) is restarted in a loop with Docker's growing back-off and a log line each time, without touching the database: read `docker compose logs worker`, fix the setting and recreate it. A frozen process that holds the interpreter lock, or a hang while the model loads, shows as `unhealthy` but is not restarted, and a database outage shows as healthy but idle (steps fail and are retried): watch `docker compose ps` and the log.
- **Read-only code:** the worker mounts `./backend/app` as `:ro` (the API keeps its writable mount so that a restart picks up your edits). The worker writes only to `/tmp` (the health file and the PyTorch cache); the root file system of the container is still writable and not read-only (hardening for change 13).
- **Model:** `paraphrase-multilingual-MiniLM-L12-v2`, 384 dimensions, CPU, offline. Both the API and the worker fail fast at start if the model is missing or returns vectors of another size. The API loads the embedder once at startup (`app.state.embedder`) and injects it into the chat endpoint. Fake embeddings (`EMBEDDER_BACKEND=fake`) exist for tests only and are refused in production.
- **Limits and what happens when one is exceeded:** `MAX_UPLOAD_MB` (413), `MAX_DOCUMENTS_PER_SUBJECT` (409), `INGESTION_QUEUE_MAX`, `INGESTION_PENDING_BYTES_MAX_MB` and `UPLOAD_MAX_IN_FLIGHT` (503 with `Retry-After`), `UPLOAD_RATE_LIMIT` (429), `MAX_PDF_PAGES`, `MAX_EXTRACTED_CHARS`, `MAX_CHUNKS_PER_DOCUMENT` and the PDF child limits (the document ends `failed` with `TOO_MANY_PAGES`, `TEXT_TOO_LARGE`, `TOO_MANY_CHUNKS`, `RESOURCE_LIMIT_EXCEEDED` or `PROCESSING_TIMEOUT`). The values are in the variables table above and in `.env.example`.
- **Bounded chunking:** a page is handed to the splitter in windows of at most 20,000 characters (cut on a paragraph, line, sentence or space), the cap of `MAX_CHUNKS_PER_DOCUMENT` is checked after each window and the job deadline is polled between windows, so a pathological text is refused in seconds instead of occupying the worker. A page that fits one window is chunked exactly as before; longer pages lose the 20-token overlap only across a window cut. The text normaliser also keeps at most 16 consecutive characters without content (whitespace, combining marks, zero-width and other invisible characters), so padding cannot inflate the cost of a document. Letters, digits, punctuation and symbols are never touched; the only real text that changes is a run of more than 16 whitespace or invisible characters (for example code indented by more than 16 spaces, 30 spaces of table padding or 20 blank lines), which is shortened to 16.
- **Database timeouts:** the API sets `statement_timeout` (`DB_STATEMENT_TIMEOUT_API_SECONDS`, 15 s) and the worker its own (60 s); both set `idle_in_transaction_session_timeout` (30 s), so a stalled client or process cannot hold a lock or a pooled connection indefinitely. A statement over the timeout is cancelled and the API answers `503`.
- **Threads and CPU:** `EMBEDDING_THREADS` defaults to the effective CPU quota of the container. Measured with 4 CPUs and 2 GiB: a 420 KB text (1,649 chunks) in about 43 s, about 2.8 cores on average, memory peak about 1.04 GiB (about 0.7 GiB idle after loading the model).
- **Linux only for PDFs:** the isolated PDF child needs Linux (resource limits). The worker image is the supported way to run it; tests that need the child run in that image.
- **Pins and the `pypdf` upgrade rule:** `pypdf`, `python-multipart`, `sentence-transformers` and `torch` are pinned exactly in `backend/pyproject.toml` and `uv.lock`. Upgrading `pypdf` is a reviewed change: read its advisories, rerun the PDF tests (`backend/tests/unit/test_pdf_*.py`, `test_loaders_*.py`) and the real-process tests.
- **Temporary bytes and backups (TD-029):** the uploaded bytes are held in `ingestion_jobs.payload` until the document is `ready` or `failed`, then set to NULL. The dead tuples, the table files, the write-ahead log and any backup, dump or replica made meanwhile still contain them (measured: about 21 MB of WAL per 10 MB job). Treat database backups as containing teachers' files for their retention period. To follow the cost (`pg_ls_waldir()` needs a superuser or `pg_monitor`):

```sql
-- dead tuples and last autovacuum of the queue table and of its TOAST table
SELECT s.relname, s.n_live_tup, s.n_dead_tup, s.last_autovacuum
FROM pg_stat_all_tables s
WHERE s.relname = 'ingestion_jobs'
   OR s.relid = (SELECT reltoastrelid FROM pg_class WHERE relname = 'ingestion_jobs');
-- size of the table with its TOAST data and indexes
SELECT pg_size_pretty(pg_total_relation_size('ingestion_jobs'));
-- WAL generated since the statistics were reset, and the WAL directory size
SELECT pg_size_pretty(wal_bytes) AS wal_generated FROM pg_stat_wal;
SELECT pg_size_pretty(sum(size)) AS wal_directory FROM pg_ls_waldir();
```

  Autovacuum removes the dead tuples but does not overwrite free pages. `VACUUM FULL ingestion_jobs` removes the bytes from the data files (about 30 ms for this small table, with a short exclusive lock) and is **manual maintenance approved by the operator** (for example before a base backup or after a sensitive upload); neither the worker nor its sweep ever runs it, and it does not clear the WAL or existing backups.
- **Manual verification without touching the development database:** use a disposable PostgreSQL 15 + pgvector container (internal Docker network, no published port, data on `tmpfs`), run `alembic upgrade head` and `alembic check` there, start the real API and worker on free ports and drive them with `curl`. The scripts and the evidence of the verification of this change are in `openspec/changes/archive/2026-11-11-document-ingestion/reports/step-13-evidence/`.

## 4. Quality commands

Backend (from `backend/`):

```bash
uv sync
uv run ruff check . && uv run ruff format --check .
uv run mypy --strict app tests
uv run pytest tests/unit
uv run pytest tests/integration --cov=app --cov-report=term-missing   # needs the db service and TEST_DATABASE_URL
uv run pytest -m realmodel tests/unit/test_embedder_realmodel.py tests/unit/test_chunker_realmodel.py   # real model; only inside the worker image (excluded by default and in CI)
```

**RAG evaluation (change `rag-golden-set-evaluation`).** `backend/tests/evaluation/` measures retrieval, refusal and source attribution of the chat pipeline on a fictitious golden set (`backend/tests/evaluation/golden_set/`, version in `VERSION`, README states that everything is fictitious). It uses the production functions and works only on the isolated test database (`TEST_DATABASE_URL`, name ending in `_test`, different from `DATABASE_URL`); it creates synthetic users, subjects, documents and conversations and deletes exactly those at the end, also when it fails. With `--create-schema` it migrates an empty test database and drops the schema it created; a database that already has a schema must be at the migration head and is never dropped.

```bash
# mechanics only (fake embedder and fake model), from backend/: what the automated suite checks
uv run python -m tests.evaluation --embedder fake --mode answers --llm fake --create-schema --env-file .env.test --env-file .env
# real embedding model (retrieval metrics and the threshold / top-k sweep): inside the backend container,
# with the harness mounted for the run (nothing in docker-compose.yml changes)
docker compose run --rm --no-deps -e PYTHONPATH=/app:/extra -e PYTHONDONTWRITEBYTECODE=1   -v <repo>/backend/tests:/eval/tests:ro -v <repo>/backend/.env.test:/eval/.env.test:ro   -v <repo>/backend/.venv/Lib/site-packages/langchain_text_splitters:/extra/langchain_text_splitters:ro   -v <output dir>:/eval/out -w /eval backend python -m tests.evaluation --mode retrieval --embedder local   --create-schema --env-file /eval/.env.test --db-host db --db-port 5432 --out /eval/out --revision <git revision>
```

The backend image has the embedding model and the Gemini client but not `langchain_text_splitters` (only the worker image has it), so the run mounts that pure-Python package from the host virtual environment; no image or dependency changes. The answers mode with the real model adds `--mode answers --llm gemini --allow-real-llm --max-calls 50 --ledger <ledger file, mounted writable>`: free tier, fictitious data only, never from CI. The ledger (`openspec/changes/archive/2026-12-18-rag-golden-set-evaluation/reports/real-request-ledger.json`) holds the total of real requests the owner authorised and what was spent. The run stops before its first call when it needs more than what is left, **reserves** its calls in the ledger before the first request (a killed process still leaves them spent) and settles the real number at the end; a ledger that cannot be written stops the run before any call. Mount the ledger's **directory** writable (a single bind-mounted file cannot be replaced atomically; the harness then writes it in place). Real runs are serial: the ledger is not locked (two processes started at the same time could both pass the check, so never start two real runs together; the rule "one authorisation, one run" assumes it). It guards against mistakes of the harness and the operator; it is not a security boundary (the file is in the repository), and only the owner raises `authorised_total`, at or above `spent` plus the requests planned. The harness builds the Gemini client with **one attempt per call** (the application's client retries on its own, which would turn one call into several requests), runs every call in one event loop, stops after two failures in a row and refuses a cap above 50 planned calls (the owner's authorisation; second attempts asked for with `--retry-failed` come on top and are reserved in the ledger too); `--pause-seconds` (default 6) spaces the calls and `--only id1,id2` repeats only some cases. Do not run it at the same time as the integration suite: both use the same `_test` database, and `--create-schema` drops the schema it created. Reports (Markdown and JSON, with the golden set version, revision, embedder, model and settings) go to `--out`; secrets are scrubbed from everything written. Unanswerable questions that reach the model are listed with their answers for a person to read; nothing grades them automatically.

**Retrieval regression (change `rag-regression-detection`).** Compares a retrieval report case by case with the committed reference `backend/tests/evaluation/retrieval_reference.json`. It reads files only: no database, no model provider. It is a manual check: CI runs its logic on synthetic reports, not the measurement, because it has no embedding model.

```bash
# 1. a report with the real embedder (the container command above, --mode retrieval --embedder local)
# 2. compare, from backend/
uv run python -m tests.evaluation.retrieval_regression compare --report <report .json>
# only to replace the reference on purpose: two separate runs, each with its own --out directory
uv run python -m tests.evaluation.retrieval_regression write-reference --report <run 1 .json> --report <run 2 .json> --replace
```

| exit | result | meaning |
|---|---|---|
| 0 | `ok` | nothing worse |
| 1 | `regression` | a case lost its source, is newly refused, an unanswerable one passes, access changed or isolation failed. `(also incomplete)` when cases are missing too |
| 2 | refused | another golden set or embedder kind, or not a retrieval report |
| 3 | `review` | a source is still reached, at a worse rank |
| 4 | `incomplete` | a case has no outcome and nothing observed is worse |
| 5 | `uncalibrated` | the reference does not record two identical runs |

Top-k, threshold and embedding model may differ: they are what is being tested and are listed as `differs`. A gain never offsets a loss. The reference records the behaviour of the code that produced it, including the cases it already misses; it is not a quality target. Replace it only in a reviewed pull request that says which cases changed and why.

**Full evaluation run (change `rag-evaluation-pipeline`, experimental, fictitious data only).** One command chains the retrieval check, the answers, the export, RAGAS, DeepEval (one pass) and the assessment. It runs on the host with the standard library only; each stage runs in its own image (backend, RAGAS, DeepEval) against a database and a network it creates for the run and removes at the end. It publishes no port, mounts no folder that holds an env file and touches no other container, volume or network. The three images must already exist; none is built or modified.

```bash
# from backend/, after `uv sync`. <run dir> is outside the repository.
# 1. rehearsal: fake models, a network without internet, no key and no cost
uv run python -m tests.evaluation.pipeline --rehearse --run-dir <run dir>
#    a provider cut can be simulated: add --simulate answers:10 (or ragas:40, deepeval:5), then --resume;
#    single failed calls with --simulate answers-fail:3,7,8 and unusable judge outputs with
#    --simulate ragas-unusable:2 (or deepeval-unusable:2)
# 2. what a real run would cost and whether it would start; sends nothing and writes nothing
uv run python -m tests.evaluation.pipeline --plan --run-dir <run dir> --revision <commit> \
  --allow-real-provider --max-requests <cap> --daily-limit <n> --used-today <n>
# 3. a real run: ONLY with the owner's authorisation, GOOGLE_API_KEY in the environment
#    the same command without --plan; add --resume to continue a partial run
```

- **Budget.** The worst case is 273 requests (49 answers, 160 RAGAS, 64 DeepEval), retries apart; the cap of a run is at most 300. The owner sets `authorised_total` in `backend/tests/evaluation/pipeline-ledger.json` (shipped at 0). The whole cap is reserved before the first request and settled at the end, so one authorisation covers one run and a resume needs its own. A killed process leaves the reservation spent. The free tier limit read on 2026-11-22 (500 requests a day) allows one full run a day; read it again in AI Studio and pass `--daily-limit` and `--used-today`.
- **Run record.** At the end of each real run the pipeline writes its line in `backend/tests/evaluation/pipeline-runs.json`, beside the ledger: commit both together. The shipped-data test uses it to refuse a calibration that leaves a whole run out.
- **Refusals (rule `refusal-2`).** A judged answer is *answered*, an *abstention* (only says that the material lacks it; left out of the means) or a *partial refusal* (says so and more; judged and in the means). A case recorded in a lower class than in the reference is a lost answer. A negation that is content ("El texto plano no ofrece cifrado") is an answer. The labelled corpus is `tests/evaluation/refusal-corpus.json`; a new wording means a new rule version.
- **Unusable judge output.** A metric whose output gives no score is asked once more, only from requests no planned metric needs; a score, 0 included, is never asked again. The report and the result file list what was retried.
- **Reference.** For a calibrated series it is the earliest measurement run by date; no figure takes part, and `test_quality_data.py` fails otherwise. A run is left out only if it is not whole, has answer problems, its retrieval check is not `ok` or it was interrupted; the publication lists every real run of the ledger.
- **Failed answer call.** A call that fails for a passing reason (no connection, no answer in time, the application deadline, 429, 500, 502, 503 or 504) is sent once more, 30 seconds later, only from requests no planned request of any stage needs: with a cap equal to the plan there is no second attempt. An obtained answer is never asked again, a safety block or any other status is not retried, and the case counts as failed (and towards the stop after two in a row) only after the second attempt. The limit is one per case per invocation. A harness run by hand does not retry unless `--retry-failed N` is given.
- **Request records.** `answers-requests.json` and each judge `trace.json` have one record per provider request: attempt, start, duration, status or error type, finish reason and token counts; never a prompt, key or error message. A metric whose output is unusable also keeps what the provider returned, cut at 20 000 characters. That text comes from fictitious material, stays in the run directory or in committed evidence, and reaches no result file or screen.
- **Retrieval first.** Anything other than `ok` or `review` stops the run before any request, unless `--accept-retrieval <result>` names it.
- **Exit codes.** 0 complete, 1 partial, 2 refused.
- **Problems in the answers** (repeated system prompt, forbidden text, failed isolation) stop the run before the judges, with no result file. They come from the stored answers, so resuming stops again: fix the cause and start a new run. Failed model calls are different: a resume asks them again.
- **Ledger lock.** `pipeline-ledger.json.lock` exists only while the ledger is being written; delete it only if no run is in progress.
- **Resume** continues in the same directory: finished stages are not repeated, stored answers and scores are not asked again. It is refused when the code, revision, models or images differ. Judges do not start while answers are missing.
- **Outputs** in the run directory: `run.json`, `logs/`, `results/<engine>.json`, `assessment.json`. Publishing a result, a reference or a calibration is a separate reviewed pull request; the pipeline writes nothing into `app/quality_data`.
- **Interrupting.** Ctrl+C removes the run's containers and network. A process killed by force cannot, and a stage that was running keeps running (and, in a real run, keeps sending up to its cap) until it is removed: remove them at once by name (`docker rm -f <name>`) (`docker ps -a --filter name=aeval-`, `docker network ls --filter name=aeval-`).
- **Diagnostic of unusable outputs** (before any calibration). Asks faithfulness of `follow-02` (input of pilot run 2) and `ans-hi04` (pilot run 1) three times each with the RAGAS judge: 12 requests planned, cap 20. It needs its own authorisation (at least 20 requests left, an `authorised_total` not used before), writes `diagnostic/diagnostic.json` and `trace.json` in a new run directory and a ledger entry of mode `diagnostic`; no result file, run record, reference or calibration. Each input reads `reproducible` (2 or 3 unusable), `intermittent` (1) or `not reproduced` (0, which does not mean solved), or `incomplete` when an attempt was not answered or never sent. It is never resumed.
- **Comparison of output formats** (`--compare-formats`, same command). The same two inputs, five times each with the function call of a measurement run and five times with a JSON schema response: 40 requests planned, cap 50, own authorisation. It adopts nothing. It writes `diagnostic/comparison.json`, `sheet.json` (the statements, without format or score), `key.json` and one trace per format. **Mark the sheet before opening any other of those files**: write `diagnostic/marks.json` as `{"s01": {"covered": ["H1"], "wrong": []}}` for every item that has statements (claims matched by meaning; `wrong` holds positions, from 0, of statements the answer does not say), a citation marker is not a claim. Then `python -m tests.evaluation.judge.formats <run dir>/diagnostic` writes `reading.json`: `meets`, `does not meet` or `inconclusive`.
- **Validation of the new format before adopting it** (`--validate-format`, same command). The three RAGAS metrics of `ans-ia01`, `ans-ia02`, `ans-ia06`, `ans-bd03`, `ans-hi01` and `follow-04` (input of pilot run 2) and of the controls C1 and C2, twice in each format: 136 requests planned, cap 160, own authorisation. It refuses an input whose text changed. It writes `diagnostic/validation.json`, `sheet.json` (statements and generated questions without verdicts, format or score, equal ones merged), `key.json` and one trace per format. **Mark before opening any other of those files**: `diagnostic/marks.json` holds, per item, `{"statements": [["A1"], true], "wrong": []}` (per statement, the listed claims it says, or for one outside the list the verdict it should get; `wrong` holds the positions, from 0, of statements that say what the text they were extracted from does not say: the answer for faithfulness, the reference for coverage; the marking rules are in the sheet) or, for a question, `{"same_question": true}`. Then `python -m tests.evaluation.judge.validation <run dir>/diagnostic` writes `reading.json`. Usable output, the controls (their absent claims extracted and judged negative), non-committal answers and 90 % of right verdicts are required of the schema format whatever happens; a missing claim or another question count against it only where the function call did not do the same in either repetition, and invented statements only when an attempt has more than the function call had in any repetition (`decides` in each fault). Undecided questions are listed in `unjudged_questions`: read them before adopting. One claim of `ans-ia02` has no expected verdict. It adopts nothing. It takes over 15 minutes: launch a real run as an independent process with its output logged. Rehearse with `--oracle expected` (must read `meets`) and `--oracle accepting` (must read `does not meet`), writing their marks with `python evaluation/rehearse_validation.py <run dir>/diagnostic` (`PYTHONPATH=.;evaluation`; it refuses a real run).
- **Comparison of two judge models** (`--compare-models --stage 1|2`, same command). The current judge `gemini-3.1-flash-lite` (control) against `gemini-3.5-flash-lite`, both with the function call; no other model can be asked and no measurement changes. Before any real request run the offline check in the RAGAS image with `--network none`, `python verify_models.py <directory with run-1.json and run-2.json>`: it passes only if every request body is byte identical with both models. Stage 1 is faithfulness of `follow-02` and `ans-hi04`, 5 times per model (40 planned, cap 50). Stage 2 is the validation cases and controls (136 planned, cap 160) and needs `--first-stage <stage 1 run dir>/diagnostic`, marked and reading `meets`. It runs only on the ground of stage 1: the same `--revision`, code, `--ragas-image` (by image id) and input files, as recorded in `diagnostic-run.json` and `models.json`; reading both stages together checks it again. Stage 1 cannot be repeated for a difference, so keep that checkout and image until stage 2 ends. A stage 1 that read `inconclusive` only for lost or unsent attempts has one second session: add `--first-session <its run dir>/diagnostic` (the committed copy under `reports/` serves). It needs the ledger that holds that first run and no other stage 1, the same image and input files, and its own authorisation; read it with `python -m tests.evaluation.judge.models <dir> --first-session <first dir>`, which reports both (and with `--first-stage` too when stage 2 follows it). There is no third session: a real second session takes only the committed ledger and a `--first-session` identical to `reports/models-stage1/`, and leaves `rag-judge-second-session.claim` in the Git directory all worktrees share (kept if anything was sent; do not delete it). A separate clone cannot be detected, so run it from one checkout, do not commit the 763 authorisation beforehand, and record its entry by Pull Request right after. Each stage needs its own authorisation and the daily quota of **both** models (`--daily-limit`, `--used-today`, `--candidate-daily-limit`, `--candidate-used-today`); a stage whose ledger entry holds any request is not run again. It writes `diagnostic/models.json`, `sheet.json` (no model or score), `key.json` and one trace per model; thinking tokens are in `models.json` when the provider reports them. **Mark before opening any other of those files**: the marks are those of the format comparison (stage 1) or of the validation (stage 2). Then `python -m tests.evaluation.judge.models <run dir>/diagnostic` (stage 2: add `--first-stage`) writes `reading.json`, with technical failures (no usable output) apart from semantic breaches. Read the `note` beside the row of the experiment: it says whether the current model broke the same rules or did not reproduce the failure, and whether attempts were lost or never sent. The sheet names no model, but a current model that gives no output leaves mostly the candidate's statements to mark, so the marking of stage 1 is only weakly blind. Confirm in AI Studio that the candidate's id exists before stage 1: a rejected model uses up the stage. It adopts nothing. Rehearse with `--rehearse`; `--cut-current` makes the control fail.
- **Offline check of the two formats** (no key, `--network none`, RAGAS image with `app`, `tests` and `evaluation` mounted as in a run): `python verify_formats.py <directory with run-1.json and run-2.json>` passes only when the two request bodies of every metric differ in the declaration of the format alone. It takes a few minutes. Run it before asking for a real comparison or validation. In a rehearsal, `--cut N`, `--unusable N` and `--fail-after N` simulate cut, empty and lost answers.

```bash
uv run python -m tests.evaluation.pipeline.diagnose --rehearse --run-dir <new dir>   # --unusable 2 to see it
uv run python -m tests.evaluation.pipeline.diagnose --plan --run-dir <new dir> --revision <commit> \
  --allow-real-provider --daily-limit <n> --used-today <n>
# the real run: the same without --plan, ONLY with the owner's authorisation and GOOGLE_API_KEY set
```

- **Calibration.** At least three complete runs of the same configuration, on different days:

```bash
python -m tests.evaluation.judge calibrate --runs <run 1>/results/ragas.json <run 2>/results/ragas.json <run 3>/results/ragas.json
```

It prints, per metric, the noise (widest difference of one case between two runs) and the accepted drop of the mean, pairing a case only when it has the same class in both runs, and lists the cases whose class changes. It refuses runs that differ in series, revision, generator or configuration, stand-in runs and runs with absent cases or missing scores. It writes nothing: the entries and their runs are published by hand, and `test_quality_data.py` recomputes them.

**Judged quality (change `rag-evaluation-framework`, experimental, fictitious data only).** Faithfulness, answer relevancy and reference answer coverage (not accuracy) of the **archived** answers, without generating them again, plus latency and token figures in every new harness report. Two stages: `export` runs in the backend environment with a disposable test database and no provider; `score.py` runs in the isolated project `backend/evaluation/` (own lock, never part of the product images) and needs only the exported file. Nothing here runs against the development stack or in CI. Judged figures are indicative (TD-118).

```bash
# 0. after the owner validates reference-answers.md: in backend/tests/evaluation/references/v0.2.json
#    write the approved (or corrected) texts and set "status": "approved" on those cases only. One status
#    covers the reference and, for a follow-up, its "standalone" question.
# 1. rebuild the blocks and export (no provider). A disposable database, never the development one; the
#    env file sets APP_ENV=test, TEST_DATABASE_URL, DATABASE_URL (a different database), JWT_SECRET and
#    POSTGRES_PASSWORD. The command prints how many cases have an approved reference.
docker network create ragfw-net
docker run -d --name ragfw-db --network ragfw-net --env-file <env-file> -e POSTGRES_USER=ragfw -e POSTGRES_DB=asistenteia pgvector/pgvector:0.8.7-pg15
docker exec ragfw-db createdb -U ragfw asistenteia_test
docker run --rm --network ragfw-net --env-file <env-file> -v <repo>:/repo:ro -v <out>:/out -w /repo/backend -e PYTHONPATH=/repo/backend <worker image> \
  python -m tests.evaluation.judge export --create-schema --source /repo/<archived answers .json> --out /out/scoring-input.json
docker rm -f ragfw-db && docker network rm ragfw-net
# 2. build the isolated scoring image (needs the worker image, which holds the embedding model)
docker build -f backend/evaluation/Dockerfile -t <image> backend/evaluation
# 3. offline check of the adapter: request counting, cap and contacted hosts (no key, no network)
docker run --rm --network none -v <repo>/backend:/b:ro -e PYTHONPATH=/b:/b/evaluation -w /b/evaluation <image> python verify_offline.py
#    in Git Bash, prefix each docker command with MSYS_NO_PATHCONV=1; the `\` continuation is for a POSIX shell
# 4. real runs, ONLY with the owner's authorisation. After any change of the references, export again (step 1).
#    <ledger-dir> holds judge-ledger.json (for this change: the change's reports/ folder)
docker run --rm -e GOOGLE_API_KEY -v <repo>/backend:/b:ro -v <out>:/out -v <ledger-dir>:/ledger -e PYTHONPATH=/b:/b/evaluation -w /b/evaluation <image> \
  python score.py spike --plan /b/tests/evaluation/spike_v0_2.json --input /out/scoring-input.json --out /out --max-requests 200 --allow-real-judge --ledger /ledger/judge-ledger.json --revision <git revision>
#    the baseline is the same with `score.py full`, no --plan, its own ledger (baseline-ledger.json) and a cap of at most 250
# 5. compare with the baseline (exit 1 when something needs a look; blocks nothing)
python -m tests.evaluation.judge compare --baseline <baseline .json> --report <new .json> --noise faithfulness=<d>,answer_relevancy=<d>,reference_coverage=<d>
python -m tests.evaluation.judge contrast --report <report .json> --decisions <owner-decisions.json> --mapping <mapping.json>
```

The ledger is a small JSON the owner creates: `{"authorised_total": N, "spent": 0, "entries": []}`; each run needs a different `authorised_total`. A case costs 5 requests (2 + 1 + 2), plus retries: a timeout, a connection error or status 429, 500, 502, 503 or 504 is sent once more after 30 s (`--retry-wait-seconds`), counted against the cap, and three failed calls in a row stop the run. A real run needs `--revision` (a label of the code that runs; while the code is uncommitted, `<short HEAD>-wt-` plus the first 10 hex digits of `cat evaluation/*.py tests/evaluation/judge/*.py | sha256sum` in `backend/`). A resume repeats the exact label. A stopped run is continued with `--resume <its run-... directory>` (mounted in the container), with the same input, plan, model and `--revision`, a new authorisation and a new `--max-requests`; only what was lost to the provider or cut by the cap is requested. An unusable result is carried over and not asked again, and a stand-in run cannot be resumed by a real one. Resume the last run of a chain: an older one forgets what the later ones got. After a resume, the requests per case count only the new ones. Citation markers are removed from what relevancy and coverage judge, not from faithfulness. Only references marked `approved` in `tests/evaluation/references/v0.2.json` are used for coverage; a `material_note` on an entry (the material covers the question only partly) is listed in the report and changes no score. `mapping.json` of the contrast is regenerated by `python -m tests.evaluation.source_review prepare`.

**Judged correctness (change `deepeval-answer-correctness`, experimental, fictitious data only).** A DeepEval (G-Eval) judgement of the archived answers against the approved references, with error types and 12 controls. Own project `backend/evaluation_deepeval/` with its own lock; it needs no embedding model. It reuses the export of step 1 above.

```bash
docker build -t <image> backend/evaluation_deepeval
# offline check: every request counted, cap, no other host, no file written (no key, no network)
docker run --rm --network none -v <repo>/backend:/b:ro -e PYTHONPATH=/b:/b/evaluation_deepeval -w /b/evaluation_deepeval <image> python verify_offline.py
# real trial, ONLY with the owner's authorisation: every case twice and the controls once
docker run --rm -e GOOGLE_API_KEY -v <repo>/backend:/b:ro -v <out>:/out -v <ledger-dir>:/ledger -e PYTHONPATH=/b:/b/evaluation_deepeval -w /b/evaluation_deepeval <image> \
  python score.py --input /out/scoring-input.json --out /out --max-requests 200 --allow-real-judge --ledger /ledger/deepeval-ledger.json --revision <label of the code>
# compare two trials (their first pass), and export any scoring report to the common format
python -m tests.evaluation.judge compare --baseline <trial .json> --report <new trial .json> --noise correctness=<d>
python -m tests.evaluation.judge export-results --report <report .json> --out <results .json>
```

A real run is refused unless every case is labelled (`tests/evaluation/references/v0.2-correctness-labels.json`: `{"origin": "human|ai_assisted", "labels": {"<case id>": "correct|partial|incorrect"}}`; the committed labels are `ai_assisted`, not a human validation), the controls of `tests/evaluation/deepeval_plan_v0_2.json` are approved and belong to answers labelled `correct`, and the input matches the committed references. The plan has no command-line override. The label is built as for RAGAS but also hashes the adapter: `<short HEAD>-wt-` plus the first 10 hex digits of `cat evaluation/*.py evaluation_deepeval/*.py tests/evaluation/judge/*.py | sha256sum` in `backend/` while the code is uncommitted. The worst case is 144 requests without retries (ceiling 200); retries, stop and `--resume` work as for RAGAS. `quality-results/1` files hold figures and identification only, never a text of a case.

**CI/CD (proposal for a later story, not implemented).** A manually dispatched workflow could run stage 1 and the deterministic comparison, and `verify_offline.py` plus `pip-audit` for the isolated lock. Judged runs stay manual while each needs an owner authorisation; no judged figure should block a merge before its noise is known.

**Single controlled run of the answers baseline (task 3.3b of `rag-golden-set-evaluation`).** Tried twice on 2026-11-23 (18 requests, 10 of 45 cases answered, the rest failed with `503` and `504` of the provider, each run stopped by the rule of two failures; see `reports/2026-11-23-answers-runs-1-and-2.md`); task 3.3b stays open (the change was archived on 2026-12-18 with that task unmarked, followed in TD-067) and a new attempt needs the owner's decision. The procedure below is what was followed. Facts: model `gemini-3.1-flash-lite`, free plan without billing; limits read by the owner in AI Studio on 2026-11-22: 15 requests per minute, 250 000 tokens per minute and 500 requests per day (per project, the day resets at midnight Pacific time); the pause of 6 seconds keeps the run at about 10 requests per minute. The golden set `v0.2-draft` sends **45** cases to the model (24 answerable, 8 follow-ups, 6 traps, 6 unanswerable, the injection question) and the ceiling of the harness is 50; a dry run with the real embedder and the fake model counted the 45 and kept the 45 answers.

Before the run, the owner: reads the usage of the day in AI Studio; edits `authorised_total` of the ledger to a value that leaves room for the 50 requests (**204 = `spent` 154, the historical estimate that is not reset or corrected, plus 50**); authorises the run expressly; and makes sure nothing else uses the key meanwhile. **One authorisation covers one run**: the run records in the ledger the total it ran under and a later run under the same value is refused before any call even when requests are left, so a second run needs a different value that the owner sets on purpose (the tool never writes `authorised_total` and never rewrites the history). The harness runs from the container as described above, with the directory of the ledger mounted writable at `/eval/out` (the file is `openspec/changes/archive/2026-12-18-rag-golden-set-evaluation/reports/real-request-ledger.json`):

```bash
python -m tests.evaluation --mode answers --embedder local --llm gemini --allow-real-llm \
  --max-calls 50 --pause-seconds 6 --ledger /eval/out/real-request-ledger.json --create-schema \
  --env-file /eval/.env.test --db-host db --db-port 5432 --out /eval/out --revision <git revision>
```

It stops by itself after two failed calls in a row and records the real number of requests in the ledger. The report keeps all the answers (fictitious data); read it before drawing conclusions, and do not compare it with the `v0.1` results without saying so.

**Role-bound mode (change `database-least-privilege`, group 9).** The same API and ingestion integration tests (the modules listed in `tests/conftest.py`, marker `least_privilege`) can run with the code under test connected as its production role instead of the superuser of the test cluster:

```bash
TEST_CLUSTER_IS_DISPOSABLE=true uv run pytest tests/integration --least-privilege -m least_privilege
```

The guarded test database is then built like production (bootstrap with the reserved `tstrole_` names, Alembic as the migrator, grants); `build_settings` (the API) uses the application role and `built_service` (the ingestion service) the worker role, while the seeding and inspection helpers keep the administrator URL, so no assertion changes. `TEST_CLUSTER_IS_DISPOSABLE=true` and `TEST_ADMIN_DATABASE_URL` (see `backend/.env.test.example`) are mandatory because the bootstrap closes `PUBLIC` on every database of the cluster: use the disposable test cluster, never the development database. `tests/integration/test_least_privilege_coverage.py` fails when an API route, a CLI subcommand or a worker path has no role-bound scenario, and `test_db_roles_effective.py` compares the privileges of the catalog with the matrix (run it with `-s` to print them).

Limits of the mode, so nobody over-reads it: the code under test is the API (`build_settings`), the ingestion service (`built_service`) and the ingestion repository sessions (`session_for`, worker role by default, `role="app"` for retrieval); seeding and inspection stay with the administrator, and repository-level tests of other modules (for example `test_chunk_retrieval`) are not in the marked list and run as before. The roles have connection limits (application 20): the fixture `release_leaked_connections` collects engines that a test left behind, and a failure with `database unavailable` in this mode means a test leaks connections, not that the limit should be raised. Do not combine, in one pytest process, the role fixtures that drop every `tstdb_%_test` database (`cluster`, used by the `test_db_*` files) with the session database of this mode: run them as separate invocations.

The real-server and real-process tests (Uvicorn started with the production arguments, killed workers, PDF child limits) run on Linux. On a Windows host where Application Control blocks the virtual environment, run the suite in the worker image with the repository mounted and `TEST_DATABASE_URL` pointing to the test database through `host.docker.internal:5442`. Coverage of `app` is 99 %: every module created by the ingestion change is at 100 % and the lines missed belong to older modules.

Frontend (from `frontend/`):

```bash
npm ci
npm run lint && npm run format:check && npm run typecheck
npm run test:coverage              # Vitest with the 70 % thresholds on components and hooks
npm run check:api-types            # fails when src/types/api.generated.ts is stale
npm run generate:api               # regenerate it from docs/api-spec.yml after a contract change
npx playwright install chromium    # once
npm run test:e2e                   # mocked browser suite (no backend); reuses ANY server already on :5173 (see 'Ports already in use')
# Against the real stack (docker compose up) - creates one student per run, see the header of the spec:
E2E_REAL_BACKEND=1 npm run test:e2e -- real-backend
```

After adding or upgrading frontend dependencies the compose frontend keeps its old `node_modules` volume: run `docker compose up -d --build -V frontend` (renews the anonymous volume).
The expiry checks need a backend with `JWT_EXPIRE_MINUTES=1`. Run it as a separate process against the `*_test` database with the settings in the process environment (never in a committed file), stop the compose backend meanwhile and start it again afterwards.

**Main flow end to end (change `main-flow-e2e`).** `frontend/e2e/main-flow.real-backend.spec.ts` walks the product through the interface (upload, processing by the worker, enrolment, question, answer with its source, and a student who is not enrolled). CI runs it, with `real-backend.spec.ts` without its expiry case, in the step `browser-flow` of the job `privileges`: API as `asistente_app`, worker as `asistente_worker`, teacher created as `asistente_cli`, fake embedder and the test model of `backend/tests/e2e_app.py` (it quotes the first retrieved block and cites it). `npm run test:e2e` alone skips these specs and needs no backend.

To run it outside CI use a **disposable** PostgreSQL with pgvector (never the compose database) on Linux, **two** empty disposable clusters (`flow` and `tests`, as in the gate below), a clean checkout without local env files (the step refuses `backend/.env`, `.env.worker`, `.env.cli`, `frontend/.env` and `.env.local`; also move any other `frontend/.env.*` away, which it does not check, TD-093; the committed `*.example` files are fine), `PG_ADMIN_USER`, `PG_ADMIN_PASSWORD`, `FLOW_HOST`, `FLOW_PORT`, `TESTS_HOST`, `TESTS_PORT`, `CI_ALLOWED_HOSTS` and `APP_ENV=test` in the environment, `uv sync --frozen --extra ingestion` done in `backend/`, `npm ci` and `npx playwright install chromium` done in `frontend/`, and then, from the repository root:

```bash
bash .github/scripts/privilege_gate.sh prerequisites
bash .github/scripts/privilege_gate.sh clusters   # refuses a cluster that is not empty and disposable: never skip it
bash .github/scripts/privilege_gate.sh flow
bash .github/scripts/privilege_gate.sh browser-flow   # own ports 18000 and 15173 (E2E_API_PORT, E2E_WEB_PORT); refuses taken ports
```

The run leaves its fictitious rows in that disposable database. Automated tests always use substitute model and embedding providers.

## 5. Branching and commits

- `main` is the integration branch and is never committed to directly once implementation starts.
- Implementation: one branch `feature/<change-name>` per OpenSpec change, created from `main` and merged back through a Pull Request. Conventional commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`) in English.
- Course delivery branches (`feature/entrega-N-AN`, `final-project-AN`) are cut from `main` only when submitting a delivery; see `academic-requirements.md` §3 and §9.
- Before committing, review which docs must be updated (see `documentation-standards.md`).

## 6. Continuous integration

GitHub Actions (`.github/workflows/ci.yml`; the actions are pinned to a commit, see the table below) on every push and Pull Request: backend lint, format check, `mypy --strict`, unit and integration tests (PostgreSQL service with pgvector, database `asistenteia_test` created in the job); frontend lint, format check, type check, unit tests and build; `pip-audit` and `npm audit` as non-blocking steps. Gemini is never called in CI. The mocked Playwright suite (`npm run test:e2e`) runs in the CI job `frontend`; the real-backend suite (`E2E_REAL_BACKEND=1`) is opt-in and does not run in CI (TD-041).

### Repository security controls (change `security-hardening-supply-chain`)

| Control | Where | What it does | Public + Free | Private + Free |
|---|---|---|---|---|
| Actions pinned to a commit | `.github/workflows/*.yml` | Every `uses:` is a 40-character SHA with the version in a comment, so a moved tag cannot change the code that runs | Free | Free (file) |
| Dependabot | `.github/dependabot.yml` and the repository setting "Dependabot security updates" | Weekly, grouped pull requests (at most three open) that move the pinned SHAs; security-update pull requests for `backend/uv.lock` and `frontend/package-lock.json`. **Nothing is merged without a person reading it** | Free | Free (verify; its runs count against the included Actions minutes) |
| CodeQL | `.github/workflows/codeql.yml` | Static analysis of Python and JavaScript/TypeScript on pull requests, `main` and weekly. Alerts are in the Security tab. **Not a required check** | Free | **Paid plan needed** (verify) |
| `SECURITY.md` | repository root | How to report a vulnerability privately; fictitious data only; no response time promised | Free | Free (file); private vulnerability reporting is a public-repository feature (verify) |
| Secret scanning, push protection | repository settings | Alerts and blocks secrets in pushes | Free | **Paid plan needed** (verify) |
| Ruleset `protect-main` | repository settings | Pull request and the checks `backend`, `frontend`, `privileges` for `main` | Free | **Not available on Free private repositories** (verify) |

Rules: a new action is added pinned (look the SHA up from the release tag with the GitHub API and write the version in the comment); a workflow never uses `pull_request_target` or a repository secret; the CodeQL job is not added to the required checks without a separate decision. To remove one control, delete its files **and its own tests** in the same pull request (the tests assert that each control exists), and switch its setting off; for the pins, restore the old pin test of `test_ci_workflow.py`. **If the repository becomes private, delete `codeql.yml` at the same time**: it would fail on every pull request. The version comment next to a SHA is checked for its shape only; the match with the release is recorded in `openspec/changes/security-hardening-supply-chain/reports/action-shas.txt`. The CodeQL upload for fork and Dependabot pull requests (read-only token) is not tested: check it at the first Dependabot pull request. Residual risks: TD-090.

### The privilege gate (job `privileges`)

Change `database-least-privilege`, decision D5. The job `privileges` of the workflow is **mandatory**: it is what makes a backend change valid with respect to PostgreSQL privileges. It runs on every push and Pull Request against two PostgreSQL 15 + pgvector 0.8.7 service containers that exist only for that run (`flow` on port 5433 and `tests` on 5434; the throwaway administrator password in the workflow belongs to containers that live for the job on the runner and protects nothing). All logic lives in `.github/scripts/privilege_gate.sh`, one step per subcommand, so the same steps can be run locally (see below):

| Step | What it proves |
|---|---|
| `prerequisites` | every variable is present, otherwise the job fails naming it; four ephemeral role credentials are generated, masked in the log and kept in a private file of the runner temp directory (never an artifact) |
| `clusters` | each cluster is local, PostgreSQL 15 with pgvector 0.8.7, a superuser session, holds only the default databases (and, for `tests`, its own `tstdb_*_test`) and no `asistente*` role; the two are different servers. Nothing destructive happens before this passes, and it is checked again right before the flag `TEST_CLUSTER_IS_DISPOSABLE=true` is exported |
| `flow` | the real commands: `db-bootstrap`, `db-migrate` (Alembic to 0006 and the grants), `db-verify` without findings, `alembic check`, then a second idempotent pass |
| `drift-selfcheck` | a privilege outside the matrix is granted on purpose: `db-verify` must fail, and `db-grants` must heal it. A verifier that cannot see drift fails the job |
| `privilege-unit` | matrix, inventory (a table without a decision fails and is named), generated SQL, `FetchedValue` columns, and the workflow and script tests |
| `role-suites` | the role-bound integration suites (marker `role_bound`): bootstrap, adoption, grants, verify, lifecycle, denied operations, paths, teacher and CLI, ORM SQL inspection, consent and TD-039 persistence, API routes, effective privileges, coverage guards |
| `roles-mode` | the existing API and ingestion tests with the code under test as its production role (`--least-privilege -m least_privilege`), in a separate process so the fixtures of the previous step cannot interfere |
| `browser-flow` | the end-to-end test of the main flow and the authentication cases in a real browser, on the verified `flow` cluster, with the restricted roles and no external model |
| `summary` | runs even after a failure: every report must exist, have no failure, no error, **no skipped test** and at least the expected number of tests (`MIN_UNIT`, `MIN_ROLE_SUITES`, `MIN_ROLES_MODE`, `MIN_BROWSER_MAIN`, `MIN_BROWSER_AUTH`; the browser tests are counted in the same total); it prints the number of privilege tests executed and appends it to the job summary |

Rules the gate keeps (and `tests/unit/test_ci_workflow.py` enforces): `permissions: contents: read` for the whole workflow, no `secrets.*`, only `push` and `pull_request` triggers (never `pull_request_target`), GitHub-hosted runner with a time limit, checkout without keeping the token, no `continue-on-error`, `|| true`, `set +e` or `exit 0` in the job, `TEST_CLUSTER_IS_DISPOSABLE` set only by the gate script, and no administrator or role credential in the job-wide environment. The ordinary `backend` job runs the integration tests with `-m "not role_bound"`; the role-bound ones need the clusters of this job and are never skipped silently.

**Branch protection (to be applied by the repository owner; this change does not modify GitHub settings).** Require these status checks on `main` before merging, with "Require branches to be up to date" and no bypass for administrators if the owner wants the gate to bind everyone:

```bash
# Proposal only: nothing in this repository runs it. Replace OWNER/REPO and review before use.
gh api -X PUT repos/OWNER/REPO/branches/main/protection --input - <<'JSON'
{
  "required_status_checks": { "strict": true, "contexts": ["backend", "privileges", "frontend"] },
  "enforce_admins": false,
  "required_pull_request_reviews": null,
  "restrictions": null
}
JSON
```

The proposal is written for a repository with a single owner: with `enforce_admins: true` and a required review the owner could not merge their own Pull Request, so both are left off here; a team should turn them on. The `contexts` field is the classic form; a ruleset with the same three checks is equivalent.

What the gate does not prove, so nobody over-reads it: it was first validated step by step against disposable clusters with `run_gate_local.sh` (the semantics of Actions, a prebuilt local runner image and internal host names) and has since run on GitHub Actions for real (the pushes of `53031a1` and `8931d67`, with `backend`, `privileges` and `frontend` green; TD-045). No Pull Request has been opened yet, so the check name `privileges` on a real Pull Request and the behaviour for forks (which get a read-only token and no secret) are still unproved, and branch protection is not available on the current plan, so the gate is advisory until it is (TD-045). The minimums of executed tests (`MIN_UNIT` 60, `MIN_ROLE_SUITES` 400, `MIN_ROLES_MODE` 480, set below the 149, 410 and 484 tests of the last local run) are floors: raise them in `.github/scripts/privilege_gate.sh` when the suites grow, otherwise a deleted group of tests could go unnoticed. Actions are pinned to major tags; pin them to commit SHAs if the supply chain of the actions is a concern.

The job names `backend`, `privileges` and `frontend` are the check names; renaming a job removes it from the required checks without any warning, which is why the workflow test pins the job and its steps.

**Running the gate locally** (note: the runner named here predates the step `browser-flow`; it does not run it, so its `summary` now reports the two browser reports as missing; run that step as described above) needs Docker and at least 6 GB of free memory: `openspec/changes/archive/2026-11-16-database-least-privilege/reports/group-10/run_gate_local.sh <output> <scenario>` creates two disposable clusters on an internal network (no published port), runs the eight steps with the semantics of Actions (the first failing step stops the job, the summary always runs) and removes everything; the scenarios `missing-prerequisite`, `foreign-database`, `same-server`, `failing-test`, `new-table`, `skipped-test`, `too-few-tests` and `drift-blind` show that the job fails and why.

## 7. Troubleshooting

- A document stays `pending`: the worker is not running or cannot reach the database (`docker compose ps worker`, `docker compose logs worker`); after `INGESTION_JOB_MAX_AGE_HOURS` an unprocessed job ends `failed` with `JOB_EXPIRED`. A document `failed` with `PROCESSING_INTERRUPTED` lost its worker `INGESTION_MAX_ATTEMPTS` times.
- Uploads answer `503 INGESTION_QUEUE_FULL`: the queue, the pending bytes or the uploads in flight are at their limit; wait for the worker (`Retry-After`) or raise the corresponding setting.
- `extension "vector" is not available`: the database image must be a pgvector-enabled image (the pinned `pgvector/pgvector:0.8.7-pg15`).
- `port is already allocated` on 5432: the compose database is published on `127.0.0.1:5442` to avoid clashes with other local PostgreSQL instances; change the mapping in `docker-compose.yml` and `TEST_DATABASE_URL` together if 5442 is taken.
- Integration tests hang or time out connecting: use `127.0.0.1`, not `localhost`, in `TEST_DATABASE_URL`.
- Integration tests abort with `TEST_DATABASE_URL is required` or `Refusing to use database`: set a dedicated `*_test` database (see §3).
- Startup error `Invalid configuration - CORS_ORIGINS ...`: set explicit origins in production and never use `*`.
- Frontend page blank or `Failed to resolve import` after a dependency change: renew the container volume (`docker compose up -d --build -V frontend`).
- A container still has an old variable, or does not see a changed one: the effective environment of an existing container is the one it was created with, not what Compose or the `.env` files say now. List the variable **names** it holds (`docker exec <container> env | cut -d= -f1 | sort`) and compare them with its `env_file`; `docker compose up -d --no-build --no-deps --dry-run <service>` prints `Recreate` when the container no longer matches the configuration. Recreate only that service (`docker compose up -d --no-build --no-deps <service>`; named volumes are kept; never use `down -v`), after stopping the services that connect to a database you are recreating. Removing a variable from a container does not rotate its value: change the secret itself if the old container could have exposed it (TD-038).
- The administrator password is lost or rejected, or a role cannot log in: do not edit files by hand. While the `db` container runs, the rotation tool resets a role through the container's local socket without needing its old password (`rotate_db_role.py alter`, see the recovery table of `reports/group-17b/rotation/README-17b6.md`); the four working roles are also re-set from `.env.roles` by `db-bootstrap`.
- Gemini key and data: the free tier of the Gemini API may use what it receives to improve Google products and is not covered by a data processing addendum, so use it only with fictitious users and documents (TD-063). The MVP runs only with fictitious data; the pilot with real students over 18 needs the conditions of TD-003, TD-063 and TD-064 first. The default model is `gemini-3.1-flash-lite`; older defaults answer 404.
- Gemini 429/blocked responses locally: switch `LLM_BACKEND=fake` and `ALLOW_FAKE_LLM=true` in `backend/.env` to keep developing without the Gemini API. Restart the backend service.

### Ports already in use

The project publishes the backend on `127.0.0.1:8000`, the frontend on `127.0.0.1:5173` and the database on `127.0.0.1:5442`. Keep those defaults in the repository. If another application (for example another course project) already listens there, do not stop it and do not edit `docker-compose.yml`:

1. **Find out who owns the port.** `docker ps --format '{{.Names}} {{.Ports}}'` shows containers of this project (`asistenteia-*`). For host processes on Windows: `Get-NetTCPConnection -State Listen -LocalPort 8000,5173` and then `Get-CimInstance Win32_Process -Filter "ProcessId=<pid>" | Select-Object CommandLine`; the command line shows the project folder. A `200` from `/api/v1/health` does **not** prove it is AsistenteIA.
2. **Use a temporary Compose override kept outside the repository** (for example in the operating system temporary folder, never committed, never containing secrets), which only moves the host ports and the two URLs that must follow them:

```yaml
# %TEMP%\asistenteia.ports.override.yml
services:
  backend:
    ports: !override
      - "127.0.0.1:18000:8000"
    environment:
      CORS_ORIGINS: "http://localhost:15173"
  frontend:
    ports: !override
      - "127.0.0.1:15173:5173"
    environment:
      CHOKIDAR_USEPOLLING: "true"
      VITE_API_URL: "http://localhost:18000/api/v1"
```

   Run `docker compose -f docker-compose.yml -f <override> config` to check the result and `docker compose -f docker-compose.yml -f <override> up -d --build`, and stop only your services afterwards (`docker compose stop backend frontend`; do not use `down -v`). Do not name the file `docker-compose.override.yml`: Compose would load it automatically.
3. **Playwright reuses whatever answers on the base URL.** `playwright.config.ts` has `reuseExistingServer: true`, and Vite uses `strictPort: 5173`. With another project's Vite on 5173, `npm run test:e2e` runs against that project's pages and proves nothing. Start your own server on a free port and point the suite at it: `npx vite --host 127.0.0.1 --port 15173 --strictPort`, then `E2E_BASE_URL=http://127.0.0.1:15173 npm run test:e2e`; stop that server afterwards. The mocked suite stubs `http://localhost:8000`, so keep `VITE_API_URL` at its default for it. The real-backend specs create users in the development database and run only with `E2E_REAL_BACKEND=1`.
4. **Integration tests hang without an error when the `db` service is stopped.** Start it with `docker compose up -d db` (this does not run migrations).
