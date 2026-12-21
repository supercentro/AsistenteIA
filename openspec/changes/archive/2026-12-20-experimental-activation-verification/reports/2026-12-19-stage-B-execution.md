# Stage B: execution report of the window of 2026-12-19

Owner authorisation (2026-12-19, quoted): "Autorizo los bloques de ejecución previamente acordados, respetando sus alcances y condiciones. El objetivo es dejar las 12 funcionalidades operativas en mi entorno local del puerto 5173. [...] Mantené los límites de consumo aprobados [...] No demores la activación por el cierre semanal de las métricas si los criterios del workflow permiten verificar ese punto posteriormente. Registralo como pendiente, sin marcarlo como completado. [...] Solicitá mi intervención únicamente ante bloqueos, operaciones no autorizadas o el enrolamiento MFA."

Evidence: `reports/evidence/stage-b/window-2026-12-19/` (outputs without addresses, credentials or tokens) and `window_seed.py`. Nothing in `docs/`, the installed workflow, the standards, skills or hooks was changed. No application code was changed.

## 1. Result at a glance

**Eleven of the twelve switches are on and passed their smoke check; the twelfth (dashboard) needs the owner; the Gemini checks are blocked by a provider error.**

| # | Switch | State | Check |
|---|---|---|---|
| 1 | Metering | on, environment read back | The chat check is withheld (provider error, section 3) |
| 2 | Activity | on | Route 200; weekly figures pending the close (section 4) |
| 3 | Topics | on | Route 200 |
| 4 | Signals | on | Route 200 |
| 5 | Teacher suggestions (browser only) | on | The page receives the value `true` |
| 6 | Preferences | on | Route 200 |
| 7 | Practice questions | on | Route 200; generation with Gemini not run |
| 8 | Student practice | on | Route 200 |
| 9 | History | on | Route 200 |
| 10 | Progress | on | Route 200 |
| 11 | Adaptive recommendations | on | Route 200 |
| 12 | Dashboard | **off** | Needs the owner's MFA enrolment (section 5) |

The database and worker containers kept their ids (`2e1b07416f34`, `889e3c341062`) in every activation; the purge task was not touched.

## 2. What was done, by block

| Block | Tasks | Result |
|---|---|---|
| 0 read-only | 13.1, 13.2 | Preflight with 0 hard failures; fresh backup `asistenteia_stageB_20261219T224010Z` in both folders (285799 bytes, 19 tables, checksums match, restore into a disposable cluster equal table by table, revision 0019) |
| A synthetic data | 13.3, 13.4 | 2 teachers and 12 students at `@seed.example.com` (accounts there went from 1 and 6 to 3 and 18), 3 subjects named `[EAV]`, 5 synthetic PDFs processed, enrolments and consent `2026-12-v3` |
| A approvals | 13.5 | Groups of 4, 5 and 12: 12 students approved, 12 `eligibility_add` audit rows, no address in any output, the owner's own accounts not approved |
| B metering | 13.6 | Switch on; **the Gemini chat failed** (section 3) |
| C activity and switches | 13.7 to 13.10 | Activity generated with the substitute model through the temporary second API (22 questions, 44 messages, 0 metering rows, loader removed); switches 2 to 6 on |
| D to E | 13.11 to 13.14 | Switches 7 to 11 on; generation with Gemini not run |
| G | 13.23 | Real 429 against the owner's stack: 6 checks passed, no provider call, limit lifted |

## 3. Blocker: provider error on the first Gemini chat

- The one allowed chat of 13.6 answered 502; the metering row says `provider_error`, 2 attempts, no HTTP status from the provider, 10 s. Calls counted: **2 of 40**.
- A provider error is a critical reason of D15: `critical-rollback.sh provider-error` ran at 22:47 UTC (every switch off; database, worker and purge unchanged; log in the evidence folder). The 11 switches of section 1 were switched on again afterwards, in order, with their smoke checks, because none of them needs the provider.
- Read-only diagnosis from the backend container, with no generation call and the key never printed: the key is present, DNS, TCP and TLS to Google work, `models.list` answers 200 in under a second, and the configured model `gemini-3.1-flash-lite` is listed with `generateContent`. The cause of the failure is therefore **not known**: it can be transient, or it can come from the free tier (the owner stated that the key is on the Free Tier, which is also the hard cap that task 1.3 asked for; I could not verify the account).
- The old backend log was lost with the recreation of the container, because the rollback recreated it.
- The approved rule is to stop at the first provider error and never retry a chat. A single retry (1 call, within the budget) is the owner's decision. Until it passes, 13.6, the main-flow half of 13.23 and the generation of 13.11 stay open. If students or teachers use the chat meanwhile and Gemini fails, the application answers the same controlled error.

## 4. Pending, not marked as done

1. **Weekly close (owner instruction).** The activity was generated on Saturday 19/12 and belongs to the week 14 to 20 December, which closes on Monday 2026-12-21 at 01:00 UTC (Sunday 20/12 at 22:00 in UTC-3). Until then the screens work and show suppressed or empty figures (F-1). After that moment the check is: the teacher of `[EAV] Bases de Datos` sees the figures of the week, with 12 active students and 22 questions, and the topics and signals respect the minimum group of 5. 13.7 stays open for this.
2. Chat with Gemini and metering row (13.6), generation of practice questions (13.11) and the main-flow half of F-3 (13.23): blocked by section 3.
3. Switch 12 and the administrator (13.15): section 5.
4. 13.16 (handover) and 13.17 (rollback, only on request) are not done; 13.16 waits for the twelve switches.
5. The owner has not yet read TD-104 (quality caveat of generated questions).

## 5. What I need from the owner

- **MFA (switch 12).** In the owner's own terminal, from the repository folder `reports/evidence/stage-b`: set `PROJECT=asistenteia`, `PROJECT_DIR` and `COMPOSE_FILES` (main compose, the upgrade override and the 0019 override, separated by `|`), run `owner-admin-setup.sh make-key <file outside the repository>`, then `create-admin admin@seed.example.com` and `enroll admin@seed.example.com`, and keep the secret in the authenticator app. Then tell me the path of the key file (only the path) and I activate switch 12 with `MFA_ENV_FILE`. The 200 of the dashboard with the administrator session is the owner's check in the browser.
- **The retry of the chat** (section 3): one call, or a different decision.

## 6. Safeguards kept

Synthetic data only (every new address ends in `@seed.example.com`); no real student; the owner's accounts and the demo data untouched and unapproved; Gemini budget 40/10 (2 used); the backup of 22:40 UTC is the basis for any restore, which was not needed and is never taken without the owner's explicit authorisation; the owner's compose files and `.env` files were not edited (an override file outside the repository carries the switches); no secret or address was printed or committed.

Rollback of the features: `bash rollback.sh` with the window environment (recreates backend and frontend without the override). Removal of the synthetic rows is a separate procedure for 13.16 and was not run.

## 7. Update after the owner's second authorisation (2026-12-19)

Owner authorisation (quoted): "Autorizo un único reintento del chat con Gemini, limitado a una llamada efectiva al proveedor, sin reintentos automáticos adicionales."

- The application retries a chat by itself (`CHAT_LLM_MAX_ATTEMPTS`, 2 by default, which is why the first failure counted 2 attempts). For the retry only, it was set to 1 through an override file outside the repository, applied with the same activation script; the default was restored right after.
- **The retry passed:** the chat answered 200 with at least one source and exactly one call was counted (3 of 40). The metering shows one `success` row next to the earlier `provider_error`. The first failure is unexplained; since the same key, model and network worked minutes later, it was most probably transient (not proven; no log of the first attempt survives).
- **13.11 and the dependent switches, with the real provider:** one generation (count 5) stored 5 drafts (0 discarded, 0 duplicates); the synthetic teacher published them without human review; a synthetic student read them, saved one practice and the views of history, progress, overview, adaptive recommendations and evolution answered 200 (`practice-run.txt`). Calls counted: **4 of 40**.
- **F-3 (13.23) is complete:** the real 429 of the application and the main flow with its source both passed.
- Open now: switch 12 and the administrator (MFA, owner), the weekly close (after 2026-12-21 01:00 UTC), the owner's reading of TD-104, and 13.16.
- The default of `CHAT_LLM_MAX_ATTEMPTS` is back to 2 (the variable is absent in the container) and the 11 switches are on.

### MFA enrolment, step by step (owner, in the owner's own terminal)

The agent never sees the key, the password or the secret. Nothing below is run through Claude Code (the script refuses to).

1. Open **Git Bash** in the folder `AsistenteIA-eav-wt/openspec/changes/experimental-activation-verification/reports/evidence/stage-b` (this folder holds the script after the pull request is merged; until then use the copy in `C:/Users/anico/AsistenteIA-local/eav/stage-b`).
2. `source /c/Users/anico/AsistenteIA-local/eav/window/owner-env.sh` (paths only, no secret).
3. `bash owner-admin-setup.sh make-key "$MFA_ENV_FILE"` creates the key file outside any repository without showing it. Keep a safe copy of that file: without it the administrator cannot sign in.
4. `bash owner-admin-setup.sh create-admin admin@seed.example.com` asks for the password twice, hidden.
5. `bash owner-admin-setup.sh enroll admin@seed.example.com` prints the `otpauth://` address and the Base32 secret **once**, only in your terminal: add it to your authenticator app, then clear the terminal. If you lose it, `admin-mfa-reset` exists.
6. Tell the agent only "done". The agent then activates switch 12 with `MFA_ENV_FILE` pointing at that file (its content is never read), checks the guards (401 anonymous, 403 teacher) and the container environment, and you sign in at `http://localhost:5173` as the administrator with your password and the six-digit code to check the dashboard (this is the 200 that the agent cannot check).

## 8. Switch 12 (2026-12-20)

- The owner generated the key, created the administrator `admin@seed.example.com` and enrolled the MFA in their own terminal. The agent never saw the key, the password or the TOTP secret; only the existence and size of the key file were checked.
- `activate-switch.sh` with the twelve switches and `MFA_ENV_FILE` (file named in the override, never read): PASS. Environment read-back matches, `MFA_MASTER_KEY` present in the backend, db and worker containers unchanged, API health 200.
- `smoke_b.py check dashboard on`: 2 passed, 0 failed (anonymous 401, teacher 403). The 200 with the administrator session is the owner's check in the browser at the local port 5173 and is NOT recorded as done.
- No Gemini call in this step: still 4 of 40.
- Still pending: owner's dashboard check (13.15), weekly close after 2026-12-21 01:00 UTC (13.7), owner's reading of TD-104 (13.11), handover (13.16).

### Owner's dashboard check (2026-12-20)

The owner logged in as administrator with MFA and reported that the usage dashboard shows the Gemini calls, failures, retries, tokens, latencies and aggregates by day and model. Task 13.15 is done on that statement.

### Dependabot alert 41 (assessment only, no change made)

- Advisory GHSA-p4f5-76q4-ffq7 (CVE-2026-140097), `vite` 8.3.5 in `frontend/package-lock.json` (range >= 8.3.0, < 8.3.7, fixed in 8.3.7), development dependency, severity critical.
- It applies only when the Vite dev server is exposed to the network. Here the container runs `npm run dev` with `server.host 0.0.0.0` inside the container, but compose publishes it only on `127.0.0.1:5173`. It is therefore reachable from the owner's own machine only, not from the network. There is no production build served from Vite.
- Risk for stage B: low (synthetic data, local loopback). Not a blocker for the handover; it is a defect to fix in its own change (bump `vite` to 8.3.7 and regenerate the lock file), which needs the owner's authorisation and a frontend rebuild.

### Bounded acceptance of TD-104 (2026-12-20)

The owner read TD-104 and accepted it exclusively for experimental use with synthetic data. TD-104 stays open until its closing criteria are met (human grading of the 55 questions, a new authorised real-model run, R-D10 and the legal and pedagogical conditions before any real student). The register `docs/technical-debt.md` was not changed in this pull request. Task 13.11 is done on that basis.
