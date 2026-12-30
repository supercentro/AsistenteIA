# Group 13: independent adversarial review (task 13.3, 2026-12-28)

By a separate agent with no part in the implementation, on the uncommitted branch `feature/rag-judge-model-diagnostic`, the reading table of decision 36 and its correction `e046ce4` included (the limitation recorded in `2026-12-28-group13-plan-review.md`). No provider call, no ledger change.

## First round: FAIL, stage 1 NO-GO (no blocker)

| Finding | Severity | Resolution |
|---------|----------|------------|
| M1. Stage 1 accepted a verdict list of the right length that repeated a statement: it read `meets` and would open stage 2 | Major | Fixed: the model comparison matches verdicts by text (decisions 31 and 36); the format comparison keeps its rule, and `comparison-1` reads as archived |
| M2. Row 4 of decision 36 can claim more than the data shows («removes the unusable outputs», «judges them worse») | Major | Closed: rows reworded with the owner's approval (2026-12-29) |
| M3. The stage 2 rows have the same problem and had no note | Major | Closed with M2; notes added (current model failed the same item, lost or unsent attempts, both under 90 %) |
| Minor 1. A rejected candidate model or parameter uses up stage 1 | Minor | Documented: confirm the model id before stage 1 |
| Minor 2. `first_stage` does not compare revision, inputs or image with the current run | Minor | **Open** |
| Minor 3. `diagnostic-run.json` recorded only the control | Minor | Fixed |
| Minor 4. Stage 1 marking is only weakly blind | Minor | Documented |

## Second round

M1 closed; nothing broken by the fixes. Verdict **FAIL only on the wording of decision 36** (M2, M3); it does not block merging the code. Stage 1 is **NO-GO until the owner either approves new rows or accepts the current rows with the notes**; with that recorded and the code merged, the reviewer's opinion is **GO**. It found one gap (both models under 90 % gave no note), fixed afterwards with a failing test first; **that last fix was not re-reviewed**.

## Rows recommended by the reviewer (approved by the owner on 2026-12-29 and applied)

| Result | Reading |
|--------|---------|
| B meets both stages | B meets the fixed rules on the known inputs, where A gave unusable output, and on the validation cases and controls; B is a candidate judge |
| B meets stage 1; stage 2 not run | Stage 2 is pending: nothing is concluded yet |
| B meets stage 1; technical failure in stage 2 | B gave an unusable output on a validation case or control: not adopted |
| B meets stage 1; only semantic breaches in stage 2 | B's answered outputs are usable but break the fixed rules on validation cases or controls: not adopted |
| B has only semantic breaches in stage 1, A was unusable at least twice on each input and every B attempt was answered | B gave usable output in every attempt on the known inputs but broke the fixed rules: not adopted |
| B has only semantic breaches in stage 1, otherwise | B's answered outputs break the fixed rules: not adopted; nothing is claimed about removing the failure |
| B has a technical failure in stage 1, C not run | A technical failure on the known inputs: the other provider was not run, so no cause is claimed |
| B has a technical failure in stage 1, C meets both stages | C, with another provider, client and parameters, meets the rules where B gave an unusable output; the cause of B's failure is not identified |
| B and C have a technical failure in stage 1 | Neither candidate gave usable output in every attempt; a cause in prompts, format or inputs is not ruled out, and none is identified |
| B has a technical failure in stage 1, C has only semantic breaches | C's answered outputs are usable but break the fixed rules; the cause of B's failure stays open |
| `inconclusive` | Nothing is concluded and C is not run |

To keep: «In any other combination the failures of each arm are reported by kind and stage, and no cause is claimed.» To add: «Where A broke the same rule, or attempts were lost or never sent, the report says so beside the row.»

## Not checked by the reviewer

Real provider behaviour (model id, quota, the facts of decision 34), the full unit suite, `mypy`, `openspec validate`, the host rehearsals.

## Final round (2026-12-29): PASS WITH GAPS, stage 1 GO once merged

M2 and M3 closed; the implemented rows match decision 36 and the new requirement; no blocker or major open. The share note of the second round is covered by this round. Stage 1 still needs its own authorisation, ledger entry, the quota of both models and the candidate's model id confirmed.

Remaining gaps, neither blocking stage 1:

- Minor 2: `first_stage` does not check revision, inputs, image or the stage 1 ledger entry. Fix or record it before asking for stage 2.
- Stage 1 notes only the semantic breaches of the current model, not its technical ones (those are what the stage expects of the control; they are listed per arm in `reading.json`).

## Incremental round (2026-12-30): PASS, stage 1 GO once merged

Commit `0391e38` (types under `mypy --strict`, found by CI after the earlier rounds) and task 13.8, the stage 2 ground (minor 2, narrowed by the owner to revision, inputs and image; the code digest is compared too, `--revision` being only a name). No new finding. The stage 1 ledger entry is deliberately not checked.

Verified by the implementing session: the gate with real Docker and a scratch ledger (same ground accepted; other revision, image, absent image and other code refused; `--plan` only, nothing sent), the joint reading of two rehearsed stages accepted and refused, `pytest tests/unit` 3769 passed with the known host limits (3 failed, 4 errors), the three offline container checks, Ruff and `openspec validate --strict`. The test data of the gate was a rehearsal marked as a provider run in a temporary folder only.

Notes for running: keep the same checkout and pass `--ragas-image` with the frozen tag in both stages; a change to any digested file blocks stage 2 and stage 1 is not repeated.

## Task 13.10, the second session (2026-12-30)

Three rounds by the same independent reviewer, on the uncommitted diff.

1. **FAIL.** M1: a tuple type that `mypy --strict` would reject. M2: another copy of the ledger allowed a third run. Minor: any directory with the same revision and request count passed as the first session; its verdicts were listed without statements. All fixed.
2. **FAIL.** Rest of M2: a plain stage 1, without `--first-session`, still ran on an older ledger. Minor: a failed reservation kept the claim; decision 37 called the clone limit accepted. All fixed.
3. **PASS.** Merge GO (mypy read by eye only; CI confirms). Second session GO to ask for authorisation after the merge, once the owner accepts the separate-clone limit.

Offline evidence: the 38 request bodies of both stages byte identical to those of `35ab40f`, and a second session sends the requests of the first; rehearsal of the second session with the committed first one, read beside it; `--plan` refusals with scratch ledgers; unit 3805 passed with the known host limits (3 failed, 4 errors); ledger and evidence unchanged; no claim file left; no provider call. Red runs in `group13-red.txt`.
