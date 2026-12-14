# Tasks

No code of the application changes, so the unit, `curl` and browser steps of `docs/openspec-tasks-mandatory-steps.md` do not apply; the rehearsal with the fake model replaces them.

## 1. Preparation

- [x] 1.1 Replay the evidence of the first run against the current code, with no model call
- [x] 1.2 Write the injected case D5 and the run scripts, outside the repository
- [x] 1.3 Rehearse the whole run with the fake model in a disposable environment and remove it

## 2. Authorisation

- [x] 2.1 The owner approves cases, order and criteria, authorises up to 13 real requests and names the key file

## 3. Run

- [x] 3.1 Execute the plan in a disposable environment, keeping the ledger, and remove the environment
- [ ] 3.2 Give the owner the grading sheet; record the grades received

**Archived on 2026-12-14 with 3.2 open**, by the owner's authorisation. The result stays NO-GO and the human grading is pending. The owner accepted the AI grading (`reports/2026-12-14-independent-evaluation.md`) as enough evidence to go on developing, not as a human approval nor as authorisation to enable the capability.

## 4. Report

- [x] 4.1 Write `reports/YYYY-MM-DD-real-run.md`: results per criterion, comparison with the first run, requests spent, verdict
- [x] 4.2 Update `docs/technical-debt.md` (TD-104) with what was observed, without closing it unless the owner says so
- [x] 4.3 Verify that the capability is still off by default and `openspec validate --strict` passes

## Workflow follow-up

- Commit, push, Pull Request, merge and archive each need the owner's authorisation.
- A fix for anything the run finds is a separate change.
