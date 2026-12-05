# Stage A (offline) final report — 2026-12-04

No real model, no Gemini key and no provider request were used. The ledger of this change is at `authorised_total` 0 and `spent` 0 with no entries. Nothing is committed, pushed or archived. The dates of the harness reports are those of the container clock (UTC, 2026-12-05).

## Decisions recorded (owner, E1 to E5)

E1 staged execution starting offline; E2 exploratory margin of 10 points, no tolerance for critical indicators, "inconclusive" state, never conclusive evidence; E3 at most six runs and about 270 estimated requests in an independent ledger (authorises nothing); E4 golden set v0.2-draft provisionally and only for this evaluation, with limits and traceability; E5 one repeated baseline.

## Implementation (offline only)

| Piece | Where |
|---|---|
| Stored option and golden-set digest in the run header and the report; the option in the ledger note | `backend/tests/evaluation/{report,runner,cases}.py` |
| `--force-preference` with the real model accepted only in `answers` mode and under the unchanged guards (allow flag, cap within the ceiling, ledger with room, new authorisation) | `backend/tests/evaluation/__main__.py` |
| Comparison tool `python -m tests.evaluation.compare` | `backend/tests/evaluation/compare.py` |
| Independent ledger, authorising nothing | `reports/real-request-ledger.json` |
| Tests | `tests/unit/test_evaluation_compare.py` (54), `tests/unit/test_evaluation_preference_runs.py` (14), `tests/integration/test_evaluation_preferences.py` (+1) |

## Verification

| Control | Result |
|---|---|
| Tests first | both new unit files failed at collection before the code (`ModuleNotFoundError: tests.evaluation.compare`, `ImportError golden_set_digest`) |
| Unit suite | 2354 passed, 11 skipped, 2 xfailed |
| Integration suite without the role-bound marker, disposable cluster | 1349 passed |
| `ruff check --no-cache`, `ruff format --check`, `mypy --strict` | clean (357 source files) |
| Mutation checks of the comparator (final code) | C1 to C6, C8 to C10, C12 to C27, C28, C29: all killed; first version 18 of 18, header mutations H5 and H6 killed |
| Dry run with the real local embedder and the fake model | baseline, repeated baseline, `answer_length=brief` and `explanation_style=step_by_step`: 45 model calls each, same digest `568aef76a3d0…`, v0.2-draft, no problems; `compare` on them: 32 paired answerable and follow-up answers, both options "pass" and a banner saying that a fake-model run proves only the mechanics |
| `openspec validate --all --strict` | 36 of 36 |
| Role-bound and privilege suites | **not run**: nothing in `backend/app`, the schema or the privileges changed; CI runs them |

Incidents: the system stopped my background jobs once for low memory (not restarted until you authorised it); a mutation was left applied by that interruption, found because 10 tests failed, reverted, and all controls were repeated afterwards.

## Independent adversarial review

First pass: PASS WITH GAPS, no Blocker, three Major (critical indicators counted only over the pairing; shares over all kinds with a wrong "about four points"; an aborted run not detected), all fixed with tests and mutation checks. Second pass (clean-context read-only agent): PASS WITH GAPS, no Blocker or Major. Its Minor findings were handled: the stale progress report was replaced by this one, blocked metrics render `n/a`, the JSON carries `model_is_fake`, "requests spent" became "model calls made", the between-baselines rule is explicit in the spec, dates were aligned, and the unequal populations of the critical counts, the ledger chosen by path, the raw-byte digest and the `--only` limitation are written in the design risks. `valid_marker` and `fallback` are complements in this harness and both are kept because the spec names both.

## Residual risks

- The comparison is exploratory by design: one model, one provisional golden set, about 32 answerable and follow-up answers behind each share (one answer is about three points), a model whose sampling is not fixed.
- The fake-model dry run proves the mechanics and the call count (45, within the cap of 50 with a margin of 5); it says nothing about a real model.
- The quota of the provider (500 requests per day, 15 per minute, read on 2026-11-20) must be read again before any real run; the plan of six runs (270 estimated requests) fits it only if the key is not used elsewhere that day.
- The ledger is chosen by path and the digest hashes raw bytes (a checkout with other line endings gives another digest and the comparison refuses the runs).
- A pass would not lift R-D10, TD-003, TD-063 and TD-064. Q8 and TD-087 (d) stay open until stage B is run and its verdict written.

## Recommendation

Stage A is complete and consistent: **GO to ask for the owner's authorisation of the first real run**, which is a separate step and is **not** requested or assumed here. Before it, the owner decides: (1) the commit, push and PR of stage A; (2) reading the quota in AI Studio and editing `authorised_total` for each run (a new, different value each time, in this change's ledger and not in another one); (3) the order of the runs (baseline first, then `step_by_step`, then the other options and the repeated baseline).
