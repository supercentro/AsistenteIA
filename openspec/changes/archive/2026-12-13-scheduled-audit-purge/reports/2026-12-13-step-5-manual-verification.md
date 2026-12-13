# Step 5 Report - Controlled verification

- Date: 2026-12-13

## End to end, disposable Compose project `purgecheck`
Repository `docker-compose.yml` with published ports removed, random credentials, image `0016-candidate`, seeded
records of 500, 366, 364 and 1 days. Run with `pythonw`.

| Case | Result |
|---|---|
| Due purge | exit 0; 500 and 366 deleted, 364 and 1 kept; one own record; containers unchanged |
| `migrate` without an image name | exit 0; Compose default name used |
| Not due | exit 0; nothing started |
| Database stopped | exit 1, `database-not-running`; nothing started |
| Image missing | exit 1, `image-missing`; nothing built |
| Wrong credential | exit 1, `command-failed`; no record; no secret in log or state |

The project, its volume and its env files were removed. The owner's containers kept their identifiers and start times.
The failure cases show real desktop notifications; that they were seen was not checked.

Not exercised with Docker: a timeout (covered by a real parent and grandchild process test) and a stopped engine.

## Registration script
On a copy where the registration command is replaced: dry run writes nothing; two triggers (daily; sign-in delayed
10 minutes), interactive, not elevated, catch-up on, one instance, 30 minute limit; installed copy answers `--status`;
a missing `.env.migrate` and a virtual environment Python are refused. No scheduled task exists afterwards.

## Deviation
The first check replaced `Register-ScheduledTask` with a function. Loading the module overwrote it and a real task,
`AsistenteIA purge CHECK`, was created, against the instruction of not activating any. Its last result was 267011
(never run). It was removed at once; no task and no default install folder remain. See lesson L76.

## Not applicable
curl and Playwright: no HTTP or user interface change.

## Rerun on the final code
The end-to-end run above was repeated after the last change to the runner, with the same results (6 cases, no
leftovers, owner's containers unchanged).

## Review and final gates
Independent adversarial review: first pass FAIL (3 major: a timeout that did not end the compose plugin, a second
registration that failed, a virtual environment interpreter in the documented command; 5 minor). All fixed; second
pass PASS WITH GAPS with 4 minor findings, also fixed afterwards and not reviewed again. Then, on the final code: 37
runner tests, 11 mutations detected, 2674 unit tests on Linux (11 skipped), `mypy --strict` and `ruff` clean,
`openspec validate --strict` and `--all` pass.
