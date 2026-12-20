# Adversarial review of PR #150 (functional-demo-environment)

Independent reviewer: a separate subagent, read-only, on head `923879a`. Sources: proposal, design, spec, tasks, guide, report, `demo-stack.sh`, `purge.sql`, `spread.sql`, diff against `origin/main`, read-only SELECTs on the running demo. The reviewer did not stop, restart or write anything; the demo stayed up.

## Confirmed as correct
Network internal; the owner's `asistenteia-*` containers untouched; purge leaves exactly 2 subjects and 14 synthetic accounts, no audit or metering, no MFA data; the week table of the guide matches the database; no activity after the anchor; citation markers fit the application's pattern (142 of 168 answers carry one); task 3.2 was truthfully open.

## Findings and resolution
| # | Severity | Finding | Resolution |
|---|---|---|---|
| 1 | Major | Guide figures wrong: 12 published questions per subject (are 24), student08 "no activity" (has 16 conversations, no practice), student04 "6 saved practices on one document" (12 attempts on 8 documents, at most 3 each), student01 "4" (8) | Guide corrected against SELECTs on the demo database |
| 2 | Major | Citation limitation of the simulated model not recorded; topic/signal checks marked PASS without a demo-data label; no spec scenario | Spec requirement "Demo data are labelled and are not a validation"; report finding 1 and check rows relabelled; guide section "What is demo data and what is validated"; design decision. Entries for `docs/technical-debt.md` and `docs/lessons-learned.md` proposed in the report and task 3.4, pending the owner's approval (this change does not edit `docs/`) |
| 3 | Major | `CODE` found six levels up: wrong after archive | `git rev-parse --show-toplevel` plus a check that `backend/app` exists; spec scenario added |
| 4 | Minor | `down` printed PASS unconditionally and could leave `spread.err` | Removes the whole demo folder and fails if any labelled object or the folder remains |
| 5 | Minor | Only conversations were asserted against the anchor | Assertions added for messages and attempts (evaluated read-only on the live demo: 0 and 0); attempt order is kept by construction, stated in `spread.sql` |
| 6 | Minor | Source password hashes stay in a failed build | `purge.sql` replaces them with an unusable value; logins are set later |
| 7 | Minor | Secrets on command lines (`POSTGRES_PASSWORD`, hash) | Database password through an env-file; hash through the script text sent on stdin, not a psql variable; hashing container with `--network none`. Throwaway demo secrets remain visible in `docker inspect`; stated here as accepted for a disposable demo |
| 8 | Minor | Port guard missed ports published by Docker; hashing container had network | Guard also checks `docker ps --filter publish`; `--network none` |
| 9 | Minor | Guide hard-coded a user path, omitted the migrate image and Windows assumptions; design cited TD-104 loosely | Guide states requirements; design reworded |
| 10 | Question | The running demo mounts the worktree | Design note and task 3.5: run `down` before removing the worktree, or use `DEMO_CODE_ROOT` |

## Verdict
Initial: FAIL (3 Major, no Blocker). After the fixes above all Majors are closed; Minors fixed or accepted as stated. Not re-run end to end: the demo is in use, so `build` was not repeated; the edited script passes `bash -n` and the new assertions were checked read-only. A rebuild proof is left for the owner's `down`/`build` or for an authorised window.
