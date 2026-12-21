# Stage B handover and weekly-close verification (2026-12-21)

Experimental use only, synthetic data only. No Gemini call, no write and no change of the owner's data were made for this report.

## 1. Weekly close verification (task 13.7)
Read 2026-12-21 01:30 UTC through the API as the owning teacher (week 14-20 December ended at 01:00 UTC):

| Subject | Enrolled / active | Questions of the week | Suppression |
|---|---|---|---|
| [EAV] Bases de Datos | 12 / 12 | 23 | earlier weeks `count: null`, `suppressed: true`; no per-student figure |

The task expected 22 questions. The extra one is the single authorised Gemini chat retry of 13.6 (one answered chat, one metering row), which belongs to the same week and the same subject; the 22 generated with the substitute model plus that one make 23. Topics: one topic (`Claves primarias y foraneas`) with 23 answers; signals: 12 students asked, 5 with a signal, shown because the group is at least 5; topics asked by fewer students are not listed. The two `[PRUEBA]` subjects show the same activity figures and empty rankings/signals (TD-116, see the scenario report of change `functional-test-scenario-data`, section 8).

## 2. State at handover
- Twelve switches on, in order: metering, activity, topics, signals, teacher suggestions (frontend, `VITE_TEACHER_RECOMMENDATIONS_ENABLED`), preferences, practice questions, student practice, history, progress, adaptive, dashboard (admin with MFA). They were switched on through an override file outside the repository on 2026-12-19; the database and worker containers were never recreated.
- Frontend rebuilt with Vite 8.3.7 (change `frontend-vite-security-update`, merged and archived).
- Accounts: teacher01, teacher02, student01 to student12 (all `@seed.example.com`), admin `admin@seed.example.com`. Subjects: `[EAV] Bases de Datos`, `[EAV] Redes`, `[EAV] Otra materia`, `[PRUEBA] Bases de Datos`, `[PRUEBA] Inteligencia Artificial`. The owner's own accounts and the 2026-11-28 `[DEMO]` data were not touched.
- Credentials: passwords of the synthetic accounts are only in `~/AsistenteIA-local/eav/window/world.json` (outside any repository, never printed). The MFA secret and `MFA_MASTER_KEY` were created and are kept by the owner; the agent never saw them.
- Gemini: 13 of 40 calls used.
- Related pull requests: #149 (functional test scenario data and guide) and #150/#151 (isolated functional demo environment, merged and archived).

## 3. Rollback and removal
- Features: `~/AsistenteIA-local/eav/stage-b/critical-rollback.sh <reason>` (closed list of reasons; a copy of the procedure is in `evidence/stage-b/`). On the owner's request, recreate the two containers without the override file.
- A database restore is never done without the owner's explicit authorisation at that moment, after a fresh backup (latest: `asistenteia_stageB_20261220T152302Z` in `~/Backups/AsistenteIA` and `AsistenteIA-copy2`).
- Removal of the synthetic rows: delete the `[EAV]` and `[PRUEBA]` subjects with their teachers and students through a removal change (the `[PRUEBA]` subjects take conversations, documents, questions and saved practice with them); `[DEMO]` and personal data are untouched.

## 4. Residual risks (all open, all accepted only for experimental synthetic use)
TD-104 (practice questions are not human-reviewed; stays OPEN, accepted by the owner on 2026-12-19 for synthetic experimental use only), TD-110, TD-111, TD-114 (real students stay NO-GO), TD-115, TD-116 (demo and `[PRUEBA]` aggregates do not validate citation behaviour), R-D10 (legal opinion on profiling, deferred; blocks any real student). The Google-side spending cap of 1.3 cannot be verified by this repository; only the call budget (40 total) was applied.
