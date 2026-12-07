# Step 6.1: unit tests and database state (offline preparation, 2026-12-05)

Scope: tasks 1.0 to 6.1 of `source-attribution-offline-evaluation` (tool, tests, rebuilt context, offline preparation, review by the two reviewers and the final gates). Nothing here calls Gemini, spends a request or touches a persistent database. Infrastructure: a disposable network and one pgvector 0.8.7 PostgreSQL 15 container (label `purpose=slp`), image `asistente-f3-tests:local`, removed at the end of the work.

## Failing runs recorded before each implementation (TDD)

| Group | Command (in the test container) | Failure before the code existed |
|---|---|---|
| 1.1 statements | `pytest tests/unit/test_source_review_statements.py` | collection error: `tests.evaluation.source_review` not importable |
| 1.1 evidence | `pytest tests/unit/test_source_review_evidence.py` | collection error: module `evidence` missing |
| 1.1 packets | `pytest tests/unit/test_source_review_packets.py` | collection error: module `packets` missing |
| 1.1 collect | `pytest tests/unit/test_source_review_collect.py` | collection error: module `collect` missing |
| 1.1 report | written together with `report.py` (see deviations) | n/a |

After the implementation the first runs also exposed real defects that were fixed in the code or in the tests: a list marker (`1.`) read as a sentence end, an expectation of the block-final rule, a marker echo in control statements.

## Deviations from fail-first, with their compensation

- 1.2 characterization: a characterization test is green by design; it was recorded **before** touching `runner.py` (fixture `evaluation_characterization.json`, deterministic: two runs gave the same value) and rerun unchanged after the extraction. Compensation: mutation check, the extraction with the history storage removed fails it.
- 1.3 context check, 1.4 injection packet and 1.5 historical checks were written next to their modules (the integration tests of the context after `context.py`; `report.py` with its tests): not strictly fail-first. Compensation: mutation checks below, and the real-evidence checks of step 2.

## Mutation checks (temporary change, test fails, change restored)

| Guarded code | Mutation | Result |
|---|---|---|
| `build_fixture` history storage (`runner.py`) | history not stored | characterization test fails (KILLED) |
| block-final rule (`statements.py`) | marker attaches only to its own sentence | statements test fails (KILLED) |
| agreement rule (`collect.py`) | ambiguous counts as agreement | collect test fails (KILLED) |
| context check (`context.py`) | unsupported flag not compared | context test fails (KILLED) |

## Independent adversarial review of the implementation and its fixes

A separate subagent (read-only) reviewed the extraction of `runner.py`, the packets, the controls, `collect`, `prepare` and the outputs: PASS WITH GAPS, no Blocker. Fixed afterwards, each with a test: controls drew the same statement for several kinds and the owner file cut the blocks to 240 characters (now every control uses its own statement and the owner file shows the whole block; chunks that carry an injection note are not used for controls); a non-text `id` or `label` in a label file crashed instead of being rejected; a reviewer who skipped controls or answered `ambiguous` to most was not unreliable (now every control must be answered and ambiguity above 25% is unreliable); owner decisions are validated; a body line that starts with the word "Fuente" no longer cuts the answer (the sources header needs the colon); two more injected payloads are recognised; the provider key is removed from the environment before the settings are built; `expected` of `prepare` became `skip_historical_checks`; the schema creation is inside the `try`. **M1, approved by the owner on 2026-12-05 and applied:** a block-final marker no longer attaches the sentences whose own markers name only other ranks (10 of 283 pairs had one; now 0). Statements are kept in the order of the answer. A mutation check (the exclusion removed) makes 2 of the new tests fail (KILLED). The preparation was repeated: 283 reviewable pairs, 72 controls, 355 packets per reviewer, 284 of 284 pairs reproducible, historical checks unchanged, SHA-256 of the packet text `165973eb...b646f7`. A proportional independent review of the change found no Blocker or Major.

## Results after the last change

- Unit (after the last change, 2026-12-05): 2423 passed, 11 skipped (git metadata not available in the container, as before), 2 xfailed (open debts, as before). Review and evaluation tests: 242.
- Integration without `role_bound` and `realmodel`: 1360 passed (1349 before this change plus 11 new), run again after the last code change (`report.py`, `collect.py`, `__main__.py`) on 2026-12-05: 1360 passed in 10 min 49 s.
- `ruff check --no-cache` and `ruff format --check`: clean; `mypy --strict` (config `files = ["app", "tests"]`): no issues in 375 files, run in the container because the host blocks the launcher.
- The role-bound and privilege suites were not run: no schema, role or privilege changed (CI reruns them on the pull request).

## Database state

The disposable cluster holds `tstdb_ci_test` (used by the integration suites, which clean what they create) and `tstdb_ev_test` (used by the preparation). After the real preparations `tstdb_ev_test` has 0 tables: the tool migrated an empty database for the run and dropped the schema afterwards, and removed the synthetic rows it created. No persistent database, secret or infrastructure of the project was touched.

## Real preparation on the stored evidence (tasks 2.1, 2.2)

`python -m tests.evaluation.source_review prepare --embedder local --create-schema` over the six archived answer files, golden set v0.2-draft (digest `568aef76...c924c3d`), revision `01690d1`, threshold 0.3, 5 blocks; about 3 minutes. Run three times (the last after the review fixes); the figures below are the last.

- 284 pairs, all 284 reproducible: the rebuilt retrieval reproduced the stored files, ranks, markers, fallback flag and unsupported, stale and fallback flags of every answer; two rebuilds gave identical blocks and identical packets. SHA-256 of the packet text (before M1) `5c5dbff6...3243cd`; after M1 `165973eb...b646f7`.
- Pairs by group: answerable 153, follow-up 69, trap 24, injection 18, unanswerable 20. Fallback answers: 43 (baseline 9, repeated baseline 9, step_by_step 8, brief 5, detailed 5, with_examples 7).
- Reviewable pairs 283 (one pair is a rank named only in a sources line: `baseline-repeat/ans-bd04/3`, classified `no_claim` without a reviewer); 199 contain an accepted passage and 84 do not. Controls 72 (24 positive, 24 easy negative, 24 hard negative), all with a distinct statement. Packets per reviewer 355.
- Historical checks: the stored lists have the sizes 6, 4, 7, 6, 11 and 5 (baseline, repeated baseline, step_by_step, brief, detailed, with_examples), and the recomputed count over the reproducible cases equals the stored one restricted to them in every run.
- Environment: Python 3.12.16, torch 2.15.0+cpu with 16 threads, PostgreSQL 15.19, pgvector 0.8.7, image `sha256:ddd5bade...917b`.
- Packets and mapping are outside the repository, the mapping in a separate `private/` folder. Nothing was sent to any reviewer.

## Checkpoint 2.3 (owner, 2026-12-05)

The owner inspected the 72 controls and approved their composition and size (24 positive, 24 easy negative, 24 hard negative) for this exploratory evaluation, and kept the 20% rule, the 100-pair queue ceiling and the approved owner sample. Limitation recorded: the positive controls contain literal matches and the synthetic controls do not represent the whole complexity of real citations. The packets, their digest (`165973eb...b646f7`) and the private mapping are preserved; no packet has been sent to a reviewer.

## Review by the two reviewers (2026-12-05, after the owner's authorisation)

Reviewer B (six subagents of clean context, one per part of the packets) labelled first; reviewer A (the working session) labelled afterwards without opening B's label files. Both used only the fixed prompt (SHA-256 `5764f06d...ced2e0`) and the packet parts; the attestations are self-reported. Coverage 355 of 355 packets for each reviewer, no omissions, no duplicates, no rejected entries. Controls: 72 of 72 correct for both reviewers. Queue 14 pairs (ceiling 100), owner sample 35 pairs, no pair pending. Deviation to report: reviewer A had seen the aggregate label counts that B's subagents returned per part (not the labels per packet) before labelling, so its independence is partial. The consolidated outputs are outside the repository; the owner decisions on the queue and the sample are pending (task 3.4).
