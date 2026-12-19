# Stage B plan: activation on the owner's stack at port 5173

Status: **plan, updated 2026-12-19 after the owner's answers. B0 is done (`2026-12-19-stage-B0-preparation.md`); the window (13.1 to 13.17) and the gates (13.23) are NOT authorised.** PR #142 was merged as `a2b4aa9` (CI and CodeQL green). Stage A is merged (PR #141, `d736822`; post-merge CI and CodeQL passed). Source decisions: design D1 to D14, tasks 1.3 to 1.7 and 13.1 to 13.23.

## 1. Decisions already taken (owner, 2026-12-19)

| Decision | Value |
|---|---|
| B2 / O2 | Option A: the activity of the synthetic students is generated with the substitute model through a temporary second API; Gemini only for the real functional tests |
| Population | 12 synthetic students (`student01..12@seed.example.com`), 2 synthetic teachers; the owner's personal accounts are preserved and not approved |
| Switches | Global, on the local experimental stack at 5173 (accepted: the owner's teacher and student accounts see the new views of their own subjects, D6) |
| Dates | Real dates, no shift on the persistent database (D11) |
| F-3 | Mandatory gate of stage B (TD-115 item 4, D14); covered by the smoke script with a synthetic address: the real 429 of the application login limiter (not Gemini) and the main flow with its source |
| Gemini call budget | At most 40 calls in total and 10 per step (answered 2026-12-19; the cap in the Google account is still to be confirmed) |
| Policy `2026-12-v3` | Approved exclusively for tests with synthetic data; legal obligations and R-D10 stay pending |
| Administrator | Synthetic `admin@seed.example.com`; the owner enrols the MFA personally and generates and keeps `MFA_MASTER_KEY` outside the repository; the agent never sees a secret (D13) |
| Rollback | The rollback of the features is authorised in advance for a closed list of critical failures; a restore of the database never is (D15) |
| Window | Option 2 (date and hours still to be fixed) |
| Not authorised | Execution of stage B, switching anything on, writing to the persistent database, calling Gemini, changing the installed workflow |

## 2. The four decisions presented separately (answered on 2026-12-19; what is still open is marked)

The owner's answers and what remains open are in `2026-12-19-stage-B-owner-approvals.md`. The tables below are the original presentation.

### 2.1 Gemini limits and quota (task 1.3, D12)

Facts: the daily and monthly limits of the application only report a status and never block the chat; the only hard cap is a budget or quota in the owner's Google account, which this change cannot set. With option A the estimate is fewer than 40 Gemini calls in total (1 smoke chat, 2 to 4 generations of practice questions, about 5 questions of the owner, the stage B gates).

| Item | Options | Recommendation |
|---|---|---|
| Budget in the Google account | (a) a spending cap or budget alert on the project of the API key; (b) none | (a), set before the first call; the plan stops if the owner cannot confirm it |
| Call budget of the smoke script | 40 / 80 / owner's number | 40 in total, 10 per step; the script aborts on reaching it |
| Limits shown by the dashboard (daily and monthly) | owner's numbers | Small values (for example 50 calls a day), so the dashboard shows the status; they do not stop anything |
| API key | the existing one / a restricted one for the trial | A restricted one if the owner can create it |
| On a provider error or 429 | stop and roll back / retry | Stop at the first one and report |

### 2.2 Wording of the privacy policy `2026-12-v3` (task 1.4, D10)

The version is already deployed (students re-accept it). The exact wording still needs the owner's approval; it is not a legal opinion (R-D10 stays open).

| Option | Effect |
|---|---|
| Approve the wording | The chat and the three dependent functionalities (saved practice, progress, adaptive) can be switched on |
| Approve it later | Switches 1 to 7 and 12 can be activated; steps 13.12 to 13.14 wait |
| Change it | A new version number and a re-acceptance by the students; to be planned separately |

### 2.3 Administrator (task 1.6, D13)

| Item | Options | Recommendation |
|---|---|---|
| Address | a synthetic `admin@…` / one of the owner's | A synthetic one on a reserved domain |
| MFA secret (shown once) | stored in the credentials file outside the repository / in the owner's own manager | The owner's choice; never in the repository, a report or a log |
| Who enrols the MFA | the owner at the terminal / the agent with the owner present | The owner present; the agent never prints the secret |
| Reach | none on subjects, documents or conversations (standards section 8) | As specified |
| If not decided | switch 12 stays off; the other eleven proceed | |

### 2.4 Execution window (task 1.7, D11)

| Item | Detail |
|---|---|
| Week boundary | The week of 14 to 20 December closes on Monday 2026-12-21 at 01:00 UTC (Sunday 20/12 at 22:00 in UTC-3), by `ENDED_GRACE = 1 h` in `activity_service.py`; at most 12 weeks are shown |
| Option 1 (tight) | All of B0 and B1 to B5 on Saturday 19 or Sunday 20/12, with the approvals and the questions done before Sunday 20/12 at 21:00 local: the first figures appear that night. Requires the owner present and decisions 2.1 to 2.3 today |
| Option 2 (recommended) | Prepare B0 now (no write to the persistent database), run the window during the week of 21/12 and read the first real figures on Sunday 27/12 at 22:00; the screens work meanwhile but show suppressed or empty figures (F-1) |
| Owner presence | Required for each authorisation of section 13 (task 1.5) and for the MFA enrolment |
| Duration | About 2 hours for the activation, plus the preparation |

## 3. Plan and order

**B0, preparation (no write to the persistent database)**
- 13.18 stage B smoke script with Gemini call counter (budget of 2.1).
- 13.19 hardened `activate-switch.sh` / `rollback.sh` (required `GUARD_CONTAINERS`, rollback checks switches off, the page check of the browser-only switch), re-rehearsed with new checksums.
- 13.20 rehearsal of the whole sequence against the owner's real compose files on a restored copy.
- 13.21 temporary second API with the substitute model (no published port, removed afterwards), modelled on `AsistenteIA-demo-data/demo_data.py`; own authorisation before it touches the persistent database.
- 13.22 preflight of the window (read-only).

**Window (each task with its own authorisation)**

| Step | Task | What | Gate before the next step |
|---|---|---|---|
| 1 | 13.1 | Read-only preflight | Containers, `0019`, switches off, purge task, worktrees, main folder clean |
| 2 | 13.2 | Verified backup in both folders | Checksums match; `pg_restore --list` reads it |
| 3 | 13.3, 13.4 | 2 teachers, 12 students, subjects, material, enrolments, consent | Counts by role and domain; no address outside the list |
| 4 | 13.5 | `approve-student` in groups of 4, 5, 12 | One audit row per change; no e-mail in output |
| 5 | 13.6 | Metering on, limits set, one Gemini chat with a citation | Exactly one metering row |
| 6 | 13.7 | Activity with the substitute model, then switch 1 | Smoke; db container and purge unchanged |
| 7 | 13.8, 13.9 | Switches 2 (topics), 3 (signals) and the browser-only suggestions | Smoke; minimum groups respected |
| 8 | 13.10 | Switch 5 (preferences) | Smoke |
| 9 | 13.11 | Switches 6 and 7 (practice questions, student practice); Gemini generation | Smoke; the owner reads TD-104 |
| 10 | 13.12 to 13.14 | Switches 8, 9, 10 | Only with 1.4 approved |
| 11 | 13.15 | `create-admin` (MFA) and switch 12 | Only with 1.6 decided; smoke |
| 12 | 13.23 | Stage B gates of F-3 | Results in the report |
| 13 | 13.16 | State report and handover | The twelve switches on; the one rollback command; removal procedure; residual risks (TD-104, TD-110, TD-111, TD-114, R-D10) |

Switch order is metering, activity, topics, signals, teacher suggestions, preferences, practice questions, student practice, history, progress, adaptive recommendations, dashboard (D8); each activation recreates only `backend` and `frontend` with `--no-deps --no-build`, through an override file outside the repository, with no `.env` edited. Rollback (13.17) is the same command without the override, on the owner's request only.

## 4. Gemini safeguards (D12)

1. The first Gemini call happens only after metering is on and the owner has confirmed the Google-account budget (2.1).
2. Call budget per step, counted from the metering rows by the smoke script, which aborts when it is reached.
3. Real rate limits stay on; stop at the first provider error or 429.
4. Only synthetic text and material; no real student data.
5. Gemini is used only for the real functional tests; the activity uses the substitute model.
6. Rollback available at every step; the backup before the first write.

## 5. GO / NO-GO

**GO to start the window:** decisions 2.1 and 2.4 answered (and 2.3 for switch 12, 2.2 for switches 8 to 10); B0 done with the rehearsal against the real compose files at 0 failures; backup verified; preflight clean; CI green on `main`. **Status 2026-12-19:** B0 done with 0 failures; CI green on `a2b4aa9`; open: the Google-account cap, the date and hours of the window, the MFA custody; the verdict and its conditions are in `2026-12-19-stage-B0-preparation.md` section 3 (conditional GO; NO-GO to start today).

**GO per switch:** its smoke passes; the db and worker containers, the purge task and the revision are unchanged; every later switch is still off; Gemini calls within the budget.

**NO-GO, stop and roll back (the rollback of the features is authorised in advance, D15; a database restore is not):** a guarded container id changes; an address outside the list appears; a response with per-student data; a 5xx on a new route; the metering does not match the calls; a provider error or 429; the owner is not present.

**Always NO-GO:** real students (R-D10, TD-114, TD-071, TD-072 open); any use not covered by the approved scope.

## 6. Risks that remain

- Figures are empty until a week ends (D11, F-1).
- The substitute model proves plumbing, not the quality of Gemini answers or questions (TD-104).
- Global switches include the owner's own accounts (D6).
- `smoke.py` of stage A does not run on the owner's stack: `smoke_b.py` of 13.18 replaces it (done in B0).
- The second API shares the persistent database: rehearsed in B0 on a temporary project (it refuses the owner's project without `--window` and the owner's separate authorisation); that authorisation is still required before it touches the persistent database.
- Persistent synthetic rows remain after stage B until the owner asks for their removal.
