# Design

## Context

- **What exists.** Twelve optional functionalities, all merged and switched off (`docs/base-standards.md` section 8; capabilities `teacher-activity-metrics`, `teacher-activity-dashboard`, `teacher-topic-ranking`, `teacher-learning-signals`, `teacher-recommendations`, `student-explanation-preferences`, `practice-question-bank`, `student-practice`, `practice-assessment`, `student-learning-progress`, `student-practice-recommendations`, `llm-usage-metering`, `llm-usage-dashboard`). Ten have a backend switch and a `VITE_` twin; the teacher suggestions have only the `VITE_` one (they are composed in the browser from the two teacher aggregates); the usage dashboard needs an `admin` account.
- **Dependencies between switches** (from `backend/.env.example`, `frontend/.env.example` and the specs): topics need the activity; signals need both; the teacher suggestions need topics and signals; student practice needs the practice questions; saved practice needs those two; progress needs those three; adaptive recommendations need those four; the dashboard shows rows only if the metering is on.
- **The owner's stack (port 5173).** Database `asistenteia` at revision `0019`, 34 accounts (1 teacher and 1 student that are the owner's, 1 teacher and 6 students of the `[DEMO]` data in `seed.example.com`, 9 teachers and 16 students in `example.com` left by earlier tests), 11 subjects. Nobody is approved. 21 of the 22 students that have a consent are still on the policy `2026-10-v1`; the current one is `2026-12-v3`. The API and the worker answer with Gemini; the code is served from the deployment worktree at `257b738`; the CLI image with `approve-student` exists. The scheduled audit purge keeps the `0016` images and must not be touched.
- **What blocks a convincing trial today.** (1) The minimum groups: the aggregates need 5 students, the signals need 5 with and 5 without a signal in the same topic, so the 6 demo students cannot show the signals. (2) Counting starts at the operator's approval, so the old demo conversations count for nothing. (3) The tool that loaded the demo data (outside the repository) predates `0019` and its checks expect the old figures. (4) The switches are global. (5) The practice questions have a documented quality problem with the real model (TD-104, TD-110, TD-111).
- **Constraints.** Windows App Control blocks the `mypy`, `alembic` and `uvicorn` launchers: servers run in containers. A script that touches the local stack lives outside the repository and never names a change worktree (TD-108). `docker compose start` and `up` are never used (the bootstrap resets the role passwords). Lessons L27 (verification must not write to the shared database), L54 (a stack that mounts a tree runs what is checked out) and L79 (a mandatory step is run, not deferred) apply.

## Goals / Non-Goals

**Goals:**
- Prove, on a disposable stack with substitute providers, that the twelve functionalities work together, in the order of their switches, through the real interface, with their denied cases and minimum groups.
- Produce a rehearsed, reversible, step-by-step procedure to have the twelve functionalities running on the owner's port 5173 with Gemini, and the evidence that it was rehearsed.
- Keep every decision that needs the owner visible and gated.

**Non-Goals:**
- Changing application code, a migration, a standard, a skill, a hook or `openspec/config.yaml`; fixing the defects the verification finds (they go through `/opsx:update` or a new change).
- Real students, any other provider, or any use of the functionalities beyond the owner's personal trial.
- Executing stage B: this change plans it and rehearses it on the disposable stack; each step of stage B needs its own authorisation when it is reached.

## Decisions

**D1. Two stages with a gate between them.** Stage A (disposable stack, substitute providers) can be implemented as soon as the artifacts are approved. Stage B (the owner's stack) is a list of authorisations, not one: backup, synthetic accounts, administrator, approvals, and each switch. Alternative rejected: a trial straight on port 5173, which mixes verification with operation (L27) and sends the first defect to Gemini.

**D2. The disposable stack is a Compose project of containers built from `main`.** Own project name and internal network, a PostgreSQL 15 with pgvector on a temporary volume, the images of `main` for API, worker and frontend, `APP_ENV=test`, `LLM_BACKEND=fake` and `EMBEDDER_BACKEND=fake` with the documented `ALLOW_FAKE_*` guards, the three database roles of production, and ports in the 18000 and 15173 range (as `privilege_gate.sh browser-flow`). The images and the seeding scripts are kept outside the repository, and the scripts used are copied to `reports/` as evidence. Alternative rejected: running the servers on the host (App Control blocks the launchers) or reusing the owner's database (L27).

**D3. Synthetic population.** At least 12 students (`student01..12@seed.example.com`), 2 teachers, 1 administrator, 2 subjects with PDF material (two documents with bookmarks and one without), loaded through the public API and the operator commands, never through SQL. The consent of the current version is accepted through the API as a student would. The seeding script refuses an address outside the reserved domain. The approval uses `approve-student` with the stdin list, in groups of 4, 5 and 12, to show the minimum.

**D4. How activity is produced.** After the approvals, students ask questions through the API with the substitute model (it cites the first fragment, which gives the topic ranking its input) and the question phrases of the fixed Spanish catalogue give the signals. A set of questions is written to make five students with a signal and five without in the same topic. The substitute model also has to generate practice questions: if it does not produce valid ones, a deterministic fixture in the seeding script supplies them to the generation route (no application code changes); this is open question O1.

**D5. Gemini on the owner's stack and its budget.** The owner keeps Gemini as the provider. The configured daily and monthly limits **only report a status** (the spec `llm-usage-dashboard` says that the chat is not blocked), so they are not a spending cap. The real controls are the metering on before the first call, a small, bounded number of questions from synthetic students, and a quota in the owner's Google account, which this change cannot configure. The owner decides before stage B whether to generate the activity of the synthetic students with the temporary second API with the substitute model (as the demo tool did, no call to Gemini) and use Gemini only for their own questions (**recommended**), or to use Gemini for everything.

**D6. The switches are global, so the owner's own accounts are inside the experiment.** There is no per-account or per-subject switch (`docs/base-standards.md` section 8 keeps them global). Turning them on gives the owner's teacher account the teacher views of its own subjects and the owner's student account the student views of the subjects where it is enrolled. The report lists the subjects and accounts. The nine `example.com` teachers and sixteen students left by earlier tests are synthetic; they stay unapproved, so they cannot appear in any figure. Alternative: a second installation (rejected: the owner wants port 5173).

**D7. Who may be approved.** Only the synthetic students that the owner lists. The owner's own student account can be approved only if the owner names it, because approval makes its activity count in the aggregates its teacher reads.

**D8. Activation by an override file, one switch at a time.** `compose.experimental.override.yml` outside the repository, in the style of `compose.demo-flags.yml`: it sets the backend and `VITE_` variables of the next switch, and the API and frontend containers are recreated with `docker compose ... up -d --no-deps --no-build backend frontend`. No `.env` file is edited. The rollback is the same command without the override. Order: metering first (so every later Gemini call is measured), then activity, topics, signals, teacher suggestions, preferences, practice questions, student practice, history, progress, adaptive recommendations, and the dashboard last, with an administrator created by `create-admin` under its own authorisation. The rollback is rehearsed in stage A.

**D9. Evidence and scripts.** Reports go to `reports/` with the pattern of `docs/openspec-tasks-mandatory-steps.md`; the real-backend Playwright specs are committed to `frontend/e2e/` and skipped unless `E2E_REAL_BACKEND=1` (test code only, scope to approve). Findings are classified as in the `adversarial-review` skill; none is fixed here.

**D10. Gate on the policy wording.** The exact wording of the policy `2026-12-v3` is pending the owner's approval (`docs/base-standards.md` section 8, not a legal opinion). Every student that chats or practises on the owner's stack accepts it, and it names the uses of saved practice, progress and recommendations, so the owner's approval of the wording is a precondition of stage B (task 1.4) and, for the three dependent functionalities, of their switches.

## Risks / Trade-offs

- **A substitute model does not prove the quality of real answers.** What stage A proves is the plumbing, the authorisation and the figures; the quality of the practice questions with Gemini stays NO-GO (TD-104) and the owner reads it in their personal trial. The report says so.
- **Fixtures can hide a defect of the real model's output.** Mitigation: only the model is replaced; validation, storage and routes are the real ones. Stage B repeats the smoke checks with Gemini on a synthetic subject.
- **Global switches on a database with the owner's accounts and test leftovers.** Mitigation: D6 and D7, the list in the report, the single-command rollback.
- **A synthetic dataset large enough to pass the minimum groups is also large enough to re-identify nobody, which is the point; it is not evidence that the minimum group protects real students.** TD-114 and TD-071 stay open and real students stay NO-GO.
- **Cost and quota with Gemini.** Limits only inform (D5). The activity of the synthetic students avoids Gemini by default.
- **Persistent rows remain after stage B** (accounts, approvals, saved practice). The removal procedure is documented and executed only when the owner asks; the backup before the first write allows to go back.
- **The disposable stack can drift from the owner's stack** (different images, fake providers). Mitigation: the images are built from the same commit that runs on 5173 and the report records both ids.
- **Time and weight.** About twelve functionalities times (off, on, denied cases, interface) is large. It is split in phases with a verdict each, so a failing phase does not hide the rest.

## Migration Plan

None: no schema or code change. Stage B writes synthetic rows through the existing operator commands and the public API and changes only the environment of two containers.

## Open Questions

- **O1.** Does the substitute LLM generate practice questions that pass the validation, or is a fixture needed (D4)? Decided during stage A, recorded in its report.
- **O2.** Should the activity of the synthetic students on the owner's stack be generated with the substitute model (D5, recommended) or with Gemini?
- **O3.** *(Answered 2026-12-18: 12 synthetic students; the owner's personal accounts are preserved and not approved.)* Which synthetic students, and whether the owner's own student account is approved (D7).
- **O4.** *(The Playwright specs of D9 were approved on 2026-12-18; the wording of `2026-12-v3` (D10) and the Gemini quota (D5) stay pending for stage B.)*
- **O5.** Whether the dashboard needs its own synthetic data in `llm_usage_events` or the metering of the trial is enough.
