# Group 11: independent adversarial review (2026-12-28)

By a separate subagent, read only. **Verdict: FAIL. The validation must not be run with the approved rules.**

| Finding | Severity | State |
|---|---|---|
| B1. "Every listed claim is extracted", "no unsupported statement" and "asks the same" are absolute for the schema arm, and the current format already fails them on these inputs in the pilot traces (`follow-04` and `ans-ia06` coverage, generated questions of `ans-hi01` and `ans-ia01`): the reading would very likely be `does not meet` whatever the format. Confirmed against the traces by the implementing session | Blocker | **Open: owner decision** (it changes approved criteria) |
| M1. `ans-ia02` A1 expects "natural groups" supported; the current format judged it unsupported in both pilots and the fragment does not use the word | Major | **Open: owner decision** |
| M2. The run takes longer than a foreground tool timeout | Major | To cover in 11.6: independent background process, as in the earlier runs |
| m1. Report, sheet and key written only at the end | Minor | Fixed test first: written after each attempt (not re-reviewed) |
| m2. A deterministic 400 of the provider on a schema request reads `inconclusive`, not `does not meet` | Minor | Accepted; schema acceptance of relevancy and claim splitting is untested against the provider |
| m3. The ledger has 20 of the 160 requests needed | Minor | Expected: needs authorisation |

Not verified by the reviewer: library source, Docker rehearsal, `verify_formats.py`, documentation.

## Second pass, after decisions 28 and 29 (same reviewer)

**Verdict: PASS WITH GAPS.** B1, M1 and m1 closed: the pilot decompositions of run 2, replayed as control and as an identical schema arm (C1 and C2 simulated), read `meets`.

| Finding | Severity | State |
|---|---|---|
| N1. "Share not lower than the control's" fails the schema arm for one verdict flipped in one repetition | Major | **Open: owner decision** |
| N2. The relative exemption covers a whole case and metric: one invented statement of the control excuses any number of the schema's; exempt questions are unjudged | Major | **Open: owner decision** |
| n1. Report, sheet and key are not written atomically; an I/O error would abort the run | Minor | Open, to fix |
| n2. The guide does not say what `wrong` means | Minor | Open, to fix |
| n3. No marking rule for a split C1 sentence whose fragment the source supports | Minor | **Open: owner decision** (fixed before running) |

## Third pass, after decision 30 (same reviewer)

**Verdict: PASS.** N1, N2, n1, n2 and n3 closed; replays of the pilot decompositions (C1, C2 and marks simulated) read `meets`, the same flip twice and invented claims read `does not meet`. Left, none blocking: TD-122 point 16 (updated after this pass); report, sheet and key are written one by one, so a kill between them makes the reading refuse, not misread. Not verified by the reviewer: Docker rehearsal, `verify_formats.py`, the provider.

## Review of PR #177 (Codex, on 3eebc44)

**P2, confirmed: verdicts assigned by position** when their texts did not match the statements, so an unjudged statement could count as judged. Fixed test first (decision 31, `group11-red.txt`). The three passes above did not find it. The fix was not re-reviewed by the subagent.
