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
