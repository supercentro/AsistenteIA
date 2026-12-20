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

## Validation of the fixes (second disposable demo, 2026-12-20)
A second demo (`DEMO_NAME=v2`, ports 18100/15273, own network, volume, folder and label) was built with the edited script while the first kept running, and removed afterwards. Only the controls touched by the fixes were checked.

| Control | Result |
|---|---|
| Code root resolved with git from the change folder; mount is the worktree `backend/app` | PASS (first attempt failed because `git -C` does not take the Git Bash path; fixed to `cd` then `git rev-parse`) |
| Port guard with Docker-published ports; hashing container with `--network none`; database password by env-file (no password in the container command or arguments) | PASS |
| Purge with the hash reset, then demo logins: no account keeps a non-argon hash; teacher01 logs in | PASS |
| New spread assertions (messages and attempts after the anchor) executed in the build with salt `demo1` | PASS (identical week table) |
| Figures of the guide still true on the rebuilt demo (activity 11/23/18/32 and 11/13/30/30, topics 5 and 5, signals 3 and 4, student05 recommendations `reinforce, look, look, start`) | PASS, as demo data |
| `down` on the second demo: PASS only after verifying that no container, volume, network or folder of that instance remains; the first demo kept running (6 containers; web 15173 and API 18000 answered 200) | PASS |
| Owner's db `2e1b07416f34` and worker `889e3c341062` unchanged; Gemini calls 13 of 40 | PASS |

Not exercised: the failure path of `down` (something left), the reset hash of a build that fails before the logins, and the rejection of a salt. They are covered by reading the code and the build's `set -u -o pipefail` only.

## Verdict
Initial: FAIL (3 Major, no Blocker). After the fixes above all Majors are closed; Minors fixed or accepted as stated. After the fixes, the rebuild proof was done on a second disposable demo (section above); the first demo was not rebuilt.
