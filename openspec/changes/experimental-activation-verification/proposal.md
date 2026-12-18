# Proposal

> Planned on 2026-12-18 after the owner approved the plan (verification first on a disposable stack with substitute models and synthetic data only; the final goal is to have the twelve optional functionalities running on the owner's local stack at port 5173, with Gemini as the provider). **Planning only.** The owner authorised nothing else: no execution, no switch, no approval of a student and no change to the persistent stack.

## Why

Twelve optional functionalities are implemented, merged and switched off. They were verified separately, change by change, with fakes and tests, but nobody has run them **together**, in the order their switches depend on each other, through the real interface, on one data set that is large enough to pass the minimum groups of the aggregates. The owner wants to try them personally on the local stack (port 5173) with Gemini. Turning twelve global switches on in a database that holds the owner's own accounts, without a rehearsal, would mix verification with operation (lesson L27) and could expose a defect to a real provider first.

## What Changes

- **Stage A, verification on a disposable stack** (the only stage this change authorises once it is approved for implementation): an isolated Compose project (own network, own database on a temporary volume, own ports, `APP_ENV=test`, substitute LLM and embedder) built from `main`, loaded with at least 12 synthetic students, 2 or more synthetic teachers, synthetic PDF material with bookmarks and one synthetic administrator. The functionalities are switched on **in dependency order** and each one is verified through the API (curl), through the real interface (Playwright MCP and a committed real-backend Playwright spec) and with its denied cases. The stack is destroyed at the end and its evidence is kept in the change.
- **Stage B, activation on the owner's local stack** (a separate gate, **not authorised by this proposal**): a procedure, with its own script outside the repository, to switch the twelve functionalities on at port 5173, keeping Gemini, by an override file and never by editing `.env`; a verified backup before and after; synthetic accounts only; the operator approves only the listed synthetic students; one switch at a time with a smoke check; a rollback that switches everything off again. Each step of stage B needs the owner's explicit authorisation when it is reached.
- **Documentation and evidence:** a section of `docs/development_guide.md` (how to activate and deactivate, with the state after), reports of every stage in the change, and entries in `docs/technical-debt.md` or `docs/lessons-learned.md` only for what the verification finds.
- A real-backend Playwright spec per group of functionalities is added to `frontend/e2e/` (test code only, skipped unless `E2E_REAL_BACKEND=1`). Any defect found is **not** fixed inside this change: it is reported, and its fix goes through `/opsx:update` or a new change (`docs/base-standards.md` section 7).

Out of scope: any change to application code, migrations, standards, skills, hooks or `openspec/config.yaml`; new functionality; a different provider than Gemini; **real students** (R-D10, TD-003, TD-072 and the legal evaluation stay open and block them); activating anything for anybody but the owner's own tests; touching the two research worktrees.

## Capabilities

### New Capabilities
- `experimental-activation-verification`: how the optional functionalities are verified and activated: the isolation and substitute providers of the verification stack, the dependency order of the switches, what each functionality must show (including its denied cases), the evidence kept, and the conditions of the separate, gated activation on the owner's persistent stack.

### Modified Capabilities
None. No requirement of an existing capability changes; the verification only observes them.

## Impact

- **Authorization and isolation:** the verification exercises the existing rules (wrong role, teacher of another subject, student not enrolled, another student's data, a student who is not approved) and must find them intact. Nothing is relaxed.
- **Personal data (GDPR):** stage A uses synthetic data only, on a database that is destroyed. Stage B writes synthetic accounts and their activity to the persistent database; the owner's own two accounts (one teacher, one student) are in that database and the switches are global, so they are covered by the decisions D6 and D7 of `design.md`. The policy version `2026-12-v3` has wording that the owner has not approved yet (base-standards section 8): it is a precondition of stage B (task 1.4).
- **External services (Gemini):** none in stage A. In stage B the chat and the generation of practice questions call Gemini with fragments of synthetic material, and a budget limit is configured first (D5).
- **Contracts:** `docs/api-spec.yml` and `docs/data-model.md` do not change. `docs/development_guide.md` gains a section. A new capability spec is created at archive.
- **Persistent stack:** untouched by stage A. Stage B changes only the environment of the API and frontend containers (recreated with `--no-deps --no-build`, never `docker compose start` or `up`) and writes synthetic rows; the database container is not restarted.
