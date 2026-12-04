# Closure assessment of `student-learning-profile` (Feature 5) — 2026-12-04

Read-only assessment on `origin/main` at `ebb11d0` (Pull Requests #49 and #50 merged). Nothing was committed, synced or archived. Disposable PostgreSQL cluster and fictitious data only; the real model was never called.

## 1. Tasks

All tasks of `tasks.md` are checked except **3.4**, which stays open on purpose: its offline part is done, its real-model part needs Q8.

Pending in the artifacts (not edited here):

| # | Item | Where |
|---|---|---|
| D1 | The header paragraph of `tasks.md` still says that section 8, Q11 and the frontend are pending; they are done | `tasks.md` line 7 |
| D2 | `prompts.md` has no entry for Feature 5 (implementation, reviews, human adjustments); needs the owner's approval, and must not invent interactions | `prompts.md` |
| D3 | `design.md` Q7 should read "executed as two Pull Requests (#49, #50)" and Q8 "open, blocks use outside development" | `design.md` |
| D4 | Feature 5 lessons (race found by CI in a test of a double activation; a guard that reads `isPending` from the render is not synchronous; copy that points to a panel that does not exist with the switch off) are not in `docs/lessons-learned.md` | `docs/lessons-learned.md` |
| D5 | TD-088 (Vitest teardown) added by this assessment (uncommitted, `docs/technical-debt.md`) | done, uncommitted |

## 2. Verifiable results

| Control | Result |
|---|---|
| CI of `main` at `ebb11d0` (run 47349191500) | `frontend`, `backend` (with `mypy --strict`), `privileges`: success |
| `openspec validate --all --strict` | 34 passed, 0 failed |
| Prompt, preference and evaluation tests on `ebb11d0` (`test_prompt_preferences`, `test_prompt_builder`, `test_evaluation_preferences`) | 111 passed |
| Frontend mutation checks on `c708b63` (merged code) | 16 of 16 detected |
| Delta specs against the main specs | `account-erasure` MODIFIED and `frontend-account-privacy` RENAMED point to requirements that exist in main; the other three capabilities are new or ADDED only |
| Persistent databases, deployments | untouched; `0011` applied to none |

## 3. Q7 and Q8

**Q7 (two Pull Requests).** Executed as recommended (#49 backend, #50 frontend). It was not blocking; it can be recorded as resolved by execution.

**Q8 (real-model comparison).** Technically possible here and repeated on the merged code (`python -m tests.evaluation --mode answers --embedder fake --llm fake`, golden set v0.2-draft, 76 cases, 40 model calls, empty disposable database per run):

| Run | Against the run on the code before the feature (`5e5d664`) |
|---|---|
| `ebb11d0`, nothing stored | rows, attribution, isolation, problems identical (only revision and preference fields differ) |
| forced `answer_length=brief`, `explanation_style=step_by_step` | identical; `problems: []` |
| forced `answer_length=detailed`, `explanation_style=with_examples` | identical; `problems: []` |

What this proves: with nothing stored the evaluated path is unchanged; with a preference the stored value reaches the production read phase of every turn and retrieval, attribution and isolation mechanics do not change.

What this does **not** prove: anything about a real model. The fake model ignores its prompt, so the criterion of design P10.5 (valid-marker share and fallback share not worse by more than the owner's margin, no increase of unsupported sources, forbidden mentions or prompt leaks, per preference) **cannot be evaluated** without the free-tier model. Q8 stays open and keeps blocking any use outside development (TD-087 (d)). A "simulated model that obeys the sentences" would only test the simulation, so it was not built.

## 4. Residual risks (all remain open)

Q8; TD-087 (policy wording and version `2026-10-v1`, no real-model measurement, Q13 restore, no rate limit by Q14, best-effort deletion tripwire); TD-085 (backups bring preferences back); TD-084; TD-072; TD-086; TD-088 (new); R-D10, TD-003, TD-063, TD-064 (real students blocked); migration `0011` and grants are a precondition of any future deploy (Q12) and need their own authorisation and a verified backup.

## 5. Recommendation

- **Sync and archive as a technical and documentary closure: GO, conditional.** Code, specs, tests and CI are consistent and verified. The conditions are administrative: the owner decides on D1 to D4 and on how to archive with task 3.4 open.
- **Real-model use or real students: NO-GO** (Q8, TD-087, R-D10, TD-003, TD-063, TD-064).

Archive needs a decision of the owner, because task 3.4 is unchecked and `openspec archive` warns about incomplete tasks. Alternatives:

1. **Archive with 3.4 open and carry Q8 as debt.** TD-087 (d) already holds it; add one sentence that 3.4's real-model part moved to a future change. Keeps every approved decision; accepts an archived change with an unchecked task.
2. **Split 3.4.** Check the offline part as 3.4 and open a new task or change for the real-model comparison (`student-preferences-real-model-evaluation`), then archive. Cleaner traceability; needs `/opsx:update` of `tasks.md`.
3. **Do not archive until Q8 is run** with the free tier on fictitious data. Needs the owner's authorisation of Q8, the margin (5 points proposed) and the ledger budget; keeps the change active.

Recommended: option 2 (honest traceability, no approved decision is changed). Options 1 and 2 both accept the risk "Q8 not measured at archive time", which is already registered.

## 6. Closing actions after the owner's decisions (2026-12-04)

Option 2 was approved. Done in the working tree, nothing committed:

- Task 3.4 split: its offline part is checked; the real-model comparison moved to the new, planning-only change `student-preferences-real-model-evaluation` (proposal, spec, design, tasks; decisions E1 to E5 pending; validates with `--strict`). Q8 and TD-087 (d) stay open and keep blocking any use outside development.
- D1 (`tasks.md` header) and D3 (`design.md`, Q7 done and Q8 still open) corrected.
- D2: section 20 added to `prompts.md` (literal prompts and approvals checked by program against the transcript; the rest marked as summaries).
- D4: lessons L63 to L66 added to `docs/lessons-learned.md`, each with its evidence.
- TD-088 kept open, with the cause stated as not determined; TD-087 (d) points to the new change.

## 7. Sync and archive (2026-12-04, local, not committed)

A first simulation on a throwaway copy failed `openspec validate --all --strict` (36 items, 1 failed): the requirement "The actions are distinct and explained" had 516 characters (limit 500). With the owner's authorisation (option 1) only its wording was changed: the clause "(students; offered whether or not the interface switch is on, decision Q11)" became the scenario "Preferences deletion with the interface switch off (decision Q11)" of the same requirement. The second simulation passed (36 of 36, requirement of 451 characters); every delta requirement appears verbatim in the synced main specs (26 of 26 plus the renamed one) and no other existing requirement changed except the intended MODIFIED one of `account-erasure`. The real archive then applied +24 added, 2 modified, 1 renamed, 0 removed, and `openspec validate --all --strict` passes (36 of 36).
