# Incremental adversarial review of the harness corrections (2026-12-10)

Same independent reviewer, read-only, no tests or containers run by it. Verdict on the corrections: **PASS WITH GAPS** (no new Blocker or Major). The three Majors and the missing mutation evidence are closed. The change as a whole is not archivable.

Verified: the V3 constant now reaches `prepare` (6 V3 cases differ between 0.45 and 0.50 while `none`, V1 and V2 differ in none); restore and header truthful; isolation and model-call criteria can fail; `command_sha256` equals the protocol v2 digest; criteria, thresholds, grid and golden set unchanged.

| Minor finding | Status |
|---|---|
| No test runs `_measure` or `run_comparison`; the self-check probes the rebound name only | Open |
| The latent `is_confident` default (and the false "calibrated" comment) is not in `technical-debt.md` | Open: recorded here and in protocol v2; fix in any change that adopts V3 or makes the constant configurable |
| Task 2.3 checked while the tests of 2.2 are not written | Fixed: unchecked |
| Results report keeps pre-correction headings and bullets | Rewritten after the corrected sweep |
| `command_sha256` covers only `context_comparison.py` | Open: limit of protocol v2 |
| The command-digest test does not check the header and has a filler assert | Open |
