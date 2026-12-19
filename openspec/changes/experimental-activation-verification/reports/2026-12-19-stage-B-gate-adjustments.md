# Stage B: minimal adjustments for the 429 gate, the rollback and the MFA (2026-12-19)

Owner authorisation (2026-12-19, quoted): "Acepto el rollback anticipado de funcionalidades y la verificación del 429 mediante el smoke con dirección sintética. [...] Autorizo los ajustes mínimos necesarios para el 429, el rollback y el MFA sin compartir secretos con el agente. [...] agrupá los ajustes en un único PR. No hagas merge ni ejecutes la etapa B. No modifiques el stack operativo, la base persistente ni el workflow instalado."

Scope: tooling and evidence of the change only (`reports/evidence/stage-b/`, `tasks.md` 1.6, 13.15, 13.17, 13.23, new 13.24, `design.md` D13, D14, new D15, `reports/stage-B-plan.md`). No application code, no `docs/`, no installed workflow, no operational stack, no persistent database, no Gemini call.

## 1. Does this satisfy F-3?

F-3 (TD-115 item 4, D14) asks for two things against the stack at 5173, with the real provider and the real limits.

| Part of the gate | What covers it now | Covered? |
|---|---|---|
| The real rate limit | `smoke_b.py check ratelimit`: wrong-password logins for one synthetic address until the first 429; earlier answers are 401 (never 5xx); `Retry-After` is an integer of 1 to 120; the response allows the browser origin and exposes the header; no provider call counted; the limit lifts after the wait. Interface wording ("Espere N segundos") by the mocked specs `auth-flow.mocked.spec.ts` and `student-chat.mocked.spec.ts` (green in CI) | **Yes**, with the residual below |
| The main flow with the real provider (upload, question, answer with a source) | The loader of 13.3 to 13.5 uploads and enrols; the one chat of 13.6 is asserted by `check metering on`: non-empty answer, not the no-material reply, at least one source, exactly one provider call counted | **Yes**, within the 40/10 call budget |

What the 429 is: the **application** login limiter (`LOGIN_RATE_LIMIT`, 10 a minute by default, per peer address), exactly what `real-backend.spec.ts` exercises with its 12 wrong logins. It is not a Gemini 429 and uses no Gemini quota. A Gemini error or 429 during the window remains a stop-and-rollback reason (D15).

Residual risks (they are not hidden by the confirmation):
- No real browser renders the message against the real server; the smoke proves the two headers a browser needs and the mocked specs prove the rendering. The Playwright guard of 5173 is untouched.
- The negative "a student who is not enrolled is denied" is covered by the CI tests, not repeated in the window.
- The check locks the logins of the owner's address for about a minute: the owner must not sign in meanwhile, and the smoke logins of the minute count in the same limit (the check tolerates an early 429).
- The origin presented is `SMOKE_WEB` unless `SMOKE_CORS_ORIGIN` is set; if the owner's `CORS_ORIGINS` lists `http://localhost:5173` and not `http://127.0.0.1:5173`, the owner (or the preflight) must give the listed one, otherwise the check fails, which is the right answer.

## 2. What changed

| File | Change |
|---|---|
| `smoke_b.py` | `check ratelimit`; main-flow assertion in `check metering on`; `check dashboard` without a second-step secret asserts 401 (anonymous) and 403 (teacher), in both states |
| `activate-switch.sh` | `MFA_ENV_FILE` (owner's file outside any git work tree; named as `env_file` of the backend in the dashboard activation only; never read; read-back tests only that the variable is present); the dashboard is refused without `MFA_ENV_FILE` or `MFA_ALREADY_CONFIGURED=1` |
| `critical-rollback.sh` (new) | `rollback.sh` plus a log line (UTC, reason) outside the repository; accepts only the closed list of D15; never touches the database |
| `owner-admin-setup.sh` (new) | `make-key`, `create-admin`, `enroll` for the owner; refuses to run without a terminal on stdin and stdout, or inside Claude Code; only `@seed.example.com` |
| `sequence.sh`, `rehearse.sh`, `rehearse-real.sh` | rehearse all of the above, with mutation checks |

Why the dashboard cannot be proved by the agent: the 404 of a switched-off dashboard is only given to an administrator, because the role guard comes before the switch (`require_usage_dashboard`). Without the second-step secret the agent can assert the guards and the container environment; the 200 is the owner's check in the browser.

## 3. Rehearsal (temporary project from the owner's compose files, disposable data, substitute model)

Output: `evidence/stage-b/rehearsal-real-compose-output.txt`; checksums: `rehearsal-real-checksums.txt`.

- 38 checks, 0 failures; 125 PASS lines in all.
- First run: 1 failure, which was a real defect of mine caught by a mutation check. The origin check looked only at `Access-Control-Expose-Headers`, which the application sends even to a refused origin; it now also requires `Access-Control-Allow-Origin` to be the origin. The rehearsal was repeated from the start after the fix.
- Mutation checks that fail as they must: the 429 check with the rehearsal limit (1000 a minute), with a refused browser origin, a rollback that leaves a switch on, a reason outside the list, a dashboard without a key file.
- The critical rollback ran with a reason from the list, left its two lines and recreated only backend and frontend; the guarded database and worker kept their ids.
- The key file was exercised with the disposable key of the run (copied inside the script, never printed): the backend read-back reported "present" and the dashboard step passed.
- The owner's stack, read only before and after: containers `2e1b07416f34`, `84f5edf5702d`, `889e3c341062`, `ad53be80df04` unchanged; revision, row digests, switches, purge task and its status identical (`real-owner-before.txt` and `real-owner-after.txt`). No `eavreal` container, volume or network remains.

## 4. Not verified

- `owner-admin-setup.sh` was checked for syntax and for its refusal without a terminal; it was not run end to end, because it needs a terminal and would write an administrator to a database. Its commands are the ones `seed_min.py` ran in the rehearsal (`create-admin`, `admin-mfa-enroll`); the first real run is the owner's, inside block F, under their own authorisation.
- The rehearsal on the harness stack (`rehearse.sh`, files `rehearsal-output.txt` and `rehearsal-checksums.txt`) was not repeated: those two files are the B0 results of older script versions, superseded by the rehearsal above, which runs the same sequence on the owner's real compose files. `rehearse.sh` was updated to stay consistent.
- This is a self-review of tooling, not an independent adversarial review; nothing here changes authentication, authorisation or personal data of the application.

## 5. Still pending before the window (owner)

1. Date and hours of the window within the week of 21/12, and presence.
2. The consumption control in the Google account (hard cap or quota; a budget only alerts).
3. Where `MFA_MASTER_KEY` is kept (the path of the owner's file) and the owner's authorisation of block F.
4. One authorisation per block, quoting its tasks (task 1.5).

Stage B was not executed, nothing was switched on, no Gemini call was made, nothing was written to the persistent database, and the PR was not merged.
