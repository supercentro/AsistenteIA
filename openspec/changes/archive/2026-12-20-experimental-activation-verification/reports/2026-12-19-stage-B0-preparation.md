# Stage B0 preparation (2026-12-19)

Scope: tasks 13.18 to 13.22, authorised by the owner on 2026-12-19 for disposable environments only (`2026-12-19-stage-B-owner-approvals.md`). Everything ran on the harness stack (own network, temporary database, substitute model) and on a temporary compose project built from the owner's real compose files. **No call to Gemini, no write to the persistent database, no switch on, no change to the owner's containers, the installed workflow or the standards.** Evidence: `evidence/stage-b/` (scripts, outputs, checksums).

## 1. Results

| Task | What was built | Result |
|---|---|---|
| 13.18 smoke | `smoke_b.py` (standard library only; fixture and state outside the repository): `init`, `check <switch> on/off`, `calls`. Counter of provider calls read from `llm_usage_events` through a read-only command (`calls-owner.sh` for the owner's stack, counting `backend='gemini'`); aborts with status 3 at 40 calls in total or 10 per step; refuses any address outside `@eav.example.com` / `@seed.example.com` and any host other than 127.0.0.1 / localhost; the browser-only switch is checked on the page the frontend serves, not on the container environment | 30 checks, 0 failures on each rehearsal (see below); the budget abort sends nothing; a chat with metering off is refused |
| 13.19 hardening | `activate-switch.sh` and `rollback.sh`: `GUARD_CONTAINERS` required and each guarded container must exist; the override must be outside any git work tree; after the recreation the environment of backend and frontend is read back and compared with the request (activation) or checked for any switch on (rollback); `COMPOSE_FILES` separated by `\|` plus optional `PROJECT_DIR` | Negative checks pass: guard required (activation and rollback), missing guarded container, foreign address, budget abort, and a **mutation check** (a leftover override keeps a switch on, the rollback fails loudly, then is repaired) |
| 13.20 real compose files | `rehearse-real.sh`: a temporary project from the owner's `docker-compose.yml` and `compose.upgrade.override.yml` (the files of the running containers' labels) plus a rehearsal override: the images of the owner's stack read-only (`asistenteia-backend/worker/frontend:latest`, `asistenteia-bootstrap:latest`, `asistenteia-migrate/cli:0019-candidate`), disposable env files, other ports (18100, 15273), the substitute model, its own database volume. The sequence of `sequence.sh` ran on it | 30 checks, 0 failures; bind mounts of backend (`app`, rw), worker (`app`, ro) and frontend identical to the owner's containers before and after the 12 activations; the guarded database and worker ids unchanged in every step; the temporary project removed (0 containers, volumes, networks, run files) |
| 13.21 second API | `second_api.py start/load/verify/stop`: same image and code (read only) as the project's backend, same network and database, no published port, `LLM_BACKEND=fake`, every `*_ENABLED` false (metering included), removed afterwards; it refuses the owner's project `asistenteia` unless `--window` and `EAV_OWNER_DB_AUTHORISED=yes` are both given (both refusals tested) | A plan of 22 questions by the 12 synthetic students left exactly 44 messages, 0 metering rows, no container; after the 14-day shift of the **disposable** database and the activity switch, the teacher's figures were 12 active students and 22 questions |
| 13.22 preflight | `preflight-window.sh`, read-only, with the cut-off `WINDOW_NOT_BEFORE_UTC` | Hard checks pass (containers running, revision `0019`, no switch on, `llm_usage_events` 0 rows, `student_metrics_eligibility` 0 rows, the `seed.example.com` baseline, purge task Ready with last result 0, main folder without tracked changes, no rehearsal container left, state identical to the reference of stage A). The only failure is the time cut-off, as it must be on Saturday 19/12 |

The owner's stack was read with `state.sh`, the purge `--status` and the scheduled-task query before and after the real-compose rehearsal: container ids, start times, ports, revision, row digests, switches, purge status, task and file hashes identical (`evidence/stage-b/real-owner-before.txt`, `real-owner-after.txt`).

## 2. Findings (reported; the first three were fixed in B0 scripts, the rest are for the window)

| # | Finding | Effect | Disposition |
|---|---|---|---|
| F-B0-1 | The metering stores `occurred_at` rounded to the hour, so a counter "calls since a timestamp" misses the calls | The Gemini budget would have counted 0 | Fixed: baseline recorded by `init` and difference of the all-time count |
| F-B0-2 | The owner's folder path contains a space (`New folder`) and `COMPOSE_FILES` was split on spaces | The activation and the rollback would have failed on the real files | Fixed: separator `\|` and `PROJECT_DIR` |
| F-B0-3 | A chat question that retrieves nothing from the material gets the controlled "no material" answer **without a model call**, so nothing is metered | A badly chosen smoke question reads as "metering broken" (and the call counter reads 0) | Fixed in the fixture contract: `chat_question` must be answerable from the subject's material; 13.6 must use a question about the real synthetic material |
| F-B0-4 | The owner's compose resolves `migrate` and `cli` to the 0016-era `latest` images; the 0019 images come from `compose.0019.override.yml` (after 0016 to 0018); the purge keeps the 0016 images on purpose and lists a different compose file (the `upg-wt` one) than the running containers' labels | Operator commands (`approve-student`, `create-admin`) must use the override chain through 0019; the activation uses the files of the containers' labels | For the window runbook (13.1, 13.5); nothing changed |
| F-B0-5 | The owner's database already holds the demo data of 2026-11-28: `docente@` and `alumno1..6@seed.example.com`, subjects marked [DEMO] | "No synthetic account exists yet" is false; the new accounts (`student01..12@`) do not collide; the demo students are not approved, so they do not count in aggregates | The preflight expects the baseline 1 teacher and 6 students; the window must not touch them |
| F-B0-6 | The page check of the browser-only switch reads the Vite dev server module `src/lib/features.ts` | It stops working if the frontend becomes a static build | Noted in `smoke_b.py`; re-check if the frontend changes |
| F-B0-7 | The restore of a backup was not rehearsed on a copy of the owner's data | The "restored copy" of 13.20 is a fresh database migrated to `0019` by the owner's own bootstrap and migrate services, not a dump of their data (reading and copying the owner's personal data was not needed and not authorised) | Compensation: 13.2 verifies the dump with `pg_restore --list` and the checksums before anything is written, and is a gate of the window |
| F-B0-8 | A reminder of a standing limit: the real-compose rehearsal ran on a network with outbound access, with the substitute model and no provider key | No Gemini call was possible or made | None |

## 3. Recommendation: GO or NO-GO to execute stage B

**Technical verdict: GO, conditional.** Stage B can start once every condition below is met; today it is **NO-GO to start** because the window is not authorised, the time cut-off is not reached and four conditions are open.

Conditions before the window (all on the owner):

1. Task 1.7: fix the date and hours of the window, that the owner is present, and the cut-off (suggested: not before Monday 2026-12-21 00:00 UTC; the first figures on Sunday 2026-12-27 at 22:00 UTC-3).
2. Task 1.3: confirm the spending cap or budget alert in the Google account (D12, safeguard 1); without it there is no first Gemini call.
3. Task 1.6: where the MFA secret is kept and who enrols it (only needed for 13.15; switch 12 waits otherwise).
4. Task 1.5: a separate authorisation for each task of section 13, with its quotation.
5. *(Done 2026-12-19 after the owner's authorisation: the backup and the restore proof passed, see `evidence/stage-b/backup-restore-proof-2026-12-19.txt`; F-B0-7 is closed for the procedure. A fresh backup is still taken in the window right before the first write.)*
6. On the day: `preflight-window.sh` with the cut-off at 0 hard failures, CI green on `main`, and the verified backup (13.2) before the first write.

Per switch, the existing rules stand: its smoke passes, the guarded containers, the purge task and the revision are unchanged, every later switch is still off, and Gemini calls stay within 40 in total and 10 per step. **Always NO-GO:** real students (R-D10, TD-114, TD-071, TD-072 open).

## 4. What is not done

13.1 to 13.17 and 13.23 (the window and the F-3 gates), the archive, any activation, any call to Gemini.
