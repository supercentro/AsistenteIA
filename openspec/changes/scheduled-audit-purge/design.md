# Design: scheduled-audit-purge

## Context

The database runs in Docker Compose on one Windows machine. Only the migrator may purge (spec "The audit is closed to
the runtime roles"), and its credential is in `backend/.env.migrate`.

## Decisions

1. **Host scheduler, not a service.** A worker or API job is impossible: no runtime role may purge. A long-lived
   container with the migrator credential would widen its exposure. `pg_cron` is not in the database image. CI cannot
   reach the local database. So: Windows Task Scheduler starting a one-off container.
2. **Daily check, weekly purge.** The task runs daily and at sign-in; the runner purges only when due. A machine that
   was off, or a stopped database, costs one day, not one week. Task Scheduler's own "restart on failure" does not
   react to exit codes, so it is not relied on.
3. **Python standard library runner** (`backend/ops/audit_purge_runner.py`): testable in the existing suite on any
   platform. A PowerShell script only registers it.
4. **Installed copy.** Registration copies the runner to `%LOCALAPPDATA%\AsistenteIA\audit-purge` with a JSON
   configuration, so switching branches in a working folder cannot change what runs. The Compose files are given at
   registration and should come from a checkout that does not move.
5. **Preflight before `compose run`.** The database container must be running and healthy, and the image must exist:
   `compose run` builds a missing image and `--no-deps` alone does not stop that.
6. **Evidence without repository changes.** The database keeps the `purge_audit` record; the runner keeps
   `state.json` and `purge.log` (last 500 lines). Neither holds command output, only a parsed count and fixed reasons.
7. **Current user, interactive, not elevated.** No stored Windows password; Docker Desktop needs the session anyway.

## Risks / Trade-offs

- Nobody signed in, or Docker Desktop stopped for long: no purge. Visible by the notification (if a session exists),
  the task's last result and `--status`. Nothing expires before December 2027.
- The task uses the migrator credential unattended: anyone who can edit the installed files as this user can run code
  with it. The same user can already read `backend/.env.migrate`; no new privilege, but a new persistence point.
- The configured Compose files and image tag can go stale after an upgrade: the run fails with a notification. If the
  Python interpreter is gone, the runner never starts: no log line and no notification, only the task's last result
  and `--status` run with another interpreter.
- Registration is validated on a copy of the script in which the registration command is textually replaced; a stub
  function is not safe, because loading the module overwrites it (lesson L76). The real one only at activation.
- The host's application control may block the scheduled process: checked only at activation.

## Migration Plan

Activation, with the owner's authorisation: register from a checkout at the merged commit, start the task once, check
`--status` and the `purge_audit` record. Rollback: the script with `-Unregister`; manual execution stays available.
