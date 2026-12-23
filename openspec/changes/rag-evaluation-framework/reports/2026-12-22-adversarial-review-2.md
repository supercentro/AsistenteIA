# Step 7.7 - Second independent adversarial review

- Date: 2026-12-22. Reviewer: a new subagent with no context of the implementation (Claude Code).
  No real provider call; no file changed (checksums of the 66 files equal before and after).
- **Verdict: FAIL** (0 blockers, 1 major, the rest minor). Task 7.7 stays open.
- On the spike: safe to run once the references are validated; worthwhile after fixing N1.

## Earlier findings
Verified as fixed: 1-9, 12 in part (N2, N4), 14 and the extra minors. Partly: 10 (no injection case),
11 (export steps incomplete, N3), 13 (N8). Not verified: that the real API accepts the requests.

## New findings (all open)

| # | Severity | Finding |
|---|---|---|
| N1 | Major | Follow-up relevancy compares the generated question with history + question, only as an embedding; the judge never sees the history. A perfect standalone question scores about 0.5-0.6. 3 of 10 spike cases, 8 of 32 baseline cases |
| N2 | Minor, before the spike | No HTTP status or provider message is kept: a rejected request cannot be diagnosed |
| N3 | Minor | No documented step turns the owner's validation into `approved`; the export command is incomplete |
| N4 | Minor | Report and trace are written only at the end; trace entries lack pass/control labels |
| N5 | Minor | Temperature, topP and safety settings are not recorded; at 0.01 G5 says little about stability |
| N6 | Minor | Claims like "." or verdicts about other statements still score |
| N7 | Minor | The first line of a footer is not checked, so a claim written there would be removed |
| N8 | Minor | Timeout, host refusal and token counting have no automated or offline check |
| N9 | Question | `score.py` does not check the input's digests: "fictitious only" rests on the operator |

## State after the fixes of 2026-12-22 (not re-reviewed)
N1 fixed (owner-approved standalone questions, pending validation), N2, N3, N4, N5, N7, N8 fixed;
N6 partly (a claim needs a letter or digit; verdicts about other statements still score, TD-118);
N9 fixed for real runs (golden set digest and approved texts). Offline verification: judge and
harness tests 307 passed, `mypy --strict app tests` clean, `verify_offline.py` all checks passed,
export rehearsed on a disposable database (32 of 32 with a fully approved copy of the references).
