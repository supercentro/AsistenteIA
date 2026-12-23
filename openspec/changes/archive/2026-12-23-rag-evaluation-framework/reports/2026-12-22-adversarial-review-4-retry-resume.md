# Focused adversarial review 4: retry, resume, citation markers, "not measured"

Date: 2026-12-22. Independent subagent, no Gemini request, no `.env` read. Checked afterwards: no file of
the worktree changed during the review; ledger `spent` 20. Scope: tasks 4.4 to 4.6.

**Verdict: FAIL (0 blockers, 3 major, 6 minor). Another real run is not advisable until fixed.**
No defect found that exceeds the cap or miscounts the ledger.

| # | Severity | Finding | Status |
|---|---|---|---|
| 1 | Major | A stand-in (`--stub-url`) run can be resumed by a real run: the fingerprint does not record the endpoint, so stand-in scores would be published as the judge's (reproduced) | see `2026-12-22-review-4-fixes.md` |
| 2 | Major | A gate the obtained scores already fail can read "not measured", against the spec: G5 with fewer than 9 pairs ignores the size of the gaps; G6 excuses a control that scored 1.0 when the original was lost, and an unusable side when the other was lost (reproduced) | see `2026-12-22-review-4-fixes.md` |
| 3 | Major | Resume asks again for unusable results (not provider losses) and the resumed report no longer shows them: a G4 failure can become a pass (reproduced) | see `2026-12-22-review-4-fixes.md` |
| 4 | Minor | `--revision` defaults to `unknown`, so runs without it match whatever the code | see `2026-12-22-review-4-fixes.md` |
| 5 | Minor | `2026-12-22-spike-go-no-go.md` is stale: total 165 is already used and its code label names the earlier code | see `2026-12-22-review-4-fixes.md` |
| 6 | Minor | Provider losses count towards "4 metrics without a usable result", whose stop is not an interruption: G5 and G6 read failed with no data | see `2026-12-22-review-4-fixes.md` |
| 7 | Minor | `según [1], [2].` leaves `según,.`; a real list `[1, 2, 3]` within the block count is removed (synthetic; not present in the stored inputs) | see `2026-12-22-review-4-fixes.md` |
| 8 | Minor | A kill while `trace.json` is rewritten makes the run unresumable (inferred); a run refused by the ledger leaves a `run-*` directory (reproduced) | see `2026-12-22-review-4-fixes.md` |
| 9 | Minor | No committed test of `score.py` (refusal order, trace seeding, manifest); docs do not mention 1 or 3; after a resume, requests per case count only the new ones | see `2026-12-22-review-4-fixes.md` |
