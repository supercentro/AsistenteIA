## Adversarial review 5 (focused): changes after review 4, and readiness of the paid baseline

**Scope**: `rag-evaluation-framework`, worktree `AsistenteIA-ragfw-wt` (uncommitted): reference coverage metric, spike ceiling 200 and real/simulated label, 32 approved references, `material_note`, the 2026-12-22 baseline export, baseline readiness.
**Sources**: change specs, design, tasks and reports; `backend/evaluation/`, `backend/tests/evaluation/`; installed `ragas` 0.4.4 in the judge image. No external request, no `.env` or key read, no repository file edited; temporary script only in `scratchpad/ragfw/review6/`.

### What was executed (no network, stand-in only)
- `tests/unit/test_judge_*.py`: 189 passed.
- `verify_offline.py`: all checks passed (5 requests per case; markers only reach faithfulness; coverage splits the reference and searches in the answer; half found gives 0.50; a follow-up without standalone question sends 4).
- `score.py full --stub-url` on `2026-12-22-scoring-input-baseline.json`: exit 0, 160 requests, 32 cases (28 answered, 4 abstentions: `ans-ia06`, `ans-hi05`, `follow-01`, `follow-02`), `follow-03` named in Notes, the note text in none of the 160 request bodies.
- Preflight on that export: provenance ok, 160 planned under cap 200. The 2026-12-21 baseline export is refused as not matching the approved texts.
- Real mode against a copy of `baseline-ledger.json` (dummy key): refused (0 authorised), exit 2, no run directory.
- Export checks: questions and answers equal the archived source report; source digest matches; blocks, citation and retrieval figures equal the 2026-12-21 export; all 32 texts and standalone questions equal the JSON, the export and the OK rows of `reference-answers.md`. The export was not regenerated from a database.

### Attempts to refute that did not succeed
- **Direction**: `_decompose_and_verify_claims(case.reference, case.answer)` decomposes the reference and uses the answer as NLI context. Correct.
- **Empty or mismatched output**: `OutputCheck` runs inside `agenerate`, before the library's empty-array shortcuts. No claims, no verdicts, a verdict count different from the claim count or a verdict outside 0/1 raise; `covered([])` raises. No path to a default 0.0 or 1.0 found.
- **Hidden retries**: instructor `max_retries=0`, google-genai `attempts=1`, every request through `GatedTransport`. The stand-in received exactly as many requests as the gate counted in all scenarios (503, timeout, wrong shape, cap). The only retry is the gate's, and it counts.
- **`material_note`**: not used by the judge, not in the reference digest, no effect on scores.
- **References against corpus**: the 32 were read against the fictitious corpus; no claim unsupported by it was found. `follow-06` keeps an unasked detail ("por ejemplo la fecha"), which counts in its denominator.

### Findings
No Blocker. No Major.

| Severity | Area | Finding | Evidence | Suggested fix |
|---|---|---|---|---|
| Minor | Budget documents | `design.md` still budgets the baseline at 7 per case: "32 cases x 7, 224, ceiling 250", "about 372 judge requests (ceiling 415)". Line 92 says the spike ceiling went from 165 to 200 and then "The ceilings (165, 250) do not change". Line 60 and task 4.6 still say "correctness" for what is now coverage | `design.md` 60, 78-86, 92; `tasks.md` 32 | Update the artifacts (160 planned, cap 200, ceilings 200/250); mark the older spike rows as historical |
| Minor | GO/NO-GO report | `2026-12-22-baseline-go-no-go.md` is stale: references "not validated", "26 rows pending", "spike cannot be repeated", input `<new scoring input>.json`. `tool-decision.md` still says 224 requests and "correctness option is not chosen yet" | those files | Supersede before presenting; name `/ledger/2026-12-22-scoring-input-baseline.json` |
| Minor | Command | In Git Bash the documented `docker run` needs `MSYS_NO_PATHCONV=1`, otherwise `-w /b/evaluation` and the `/ledger`, `/b` arguments are rewritten. PowerShell does not rewrite them, but the `\` continuation in the development guide does not work there. A failure of this kind happens before the reservation | command in the GO/NO-GO; `development_guide.md` step 4 | State the shell; give one line with the prefix |
| Minor | Code label | The baseline doc does not say how to hash. Concatenated contents (as in `spike-go-no-go-2.md`) and a hash of the `sha256sum` listing give different labels. Current concatenated value: `de8f60a-wt-49a71bc462`. The code accepts any non-empty string (`x` was accepted by the stand-in), and the label is the only code identity in the resume fingerprint | `resume.py` `fingerprint`, `endpoint_of` | Put the literal command and label in the new GO/NO-GO; reuse the exact label on resume; recompute if any hashed file changes before the run |
| Minor | Metric validity | The library's decomposition runs with `atomicity=low`, `coverage=low`, whose examples drop details, which would raise coverage. Neither value appears in the metric settings (only pinned through the tool version). In the real spike's decompositions of the references (10 cases, 2 passes) no omission was seen; the model did add a referent ("La Constitución española" for `follow-08`) | `factual_correctness/util.py`; `spike/run-20261222T191014Z-spike/trace.json` | After the baseline, compare the traced claims with each reference (no request needed); record in TD-118 |
| Minor | Comparison | `PRODUCER_FIELDS` omits `endpoint`; a stand-in report uses the same default judge name and settings, so `compare` would accept it against the real baseline. A full-mode stand-in report shows only `endpoint: stand-in`, without the "these are not results" wording of the spike | `comparison.py`; `score.py` full branch | Add `endpoint` to the producer fields; add the label to the full report |
| Question | Metric validity | Coverage has never run with the real judge, and G4/G5/G6 were measured with factual correctness, so there is no repeat-noise figure for `reference_coverage` (`compare` then treats any difference as review). The judge does not see the question, and several one-claim references depend on it ("Se evita con la normalización.", "Fueron las elecciones municipales.") | `scoring.py`; reference file; TD-118 (16) | Owner accepts that the first baseline is also the first trial of this metric; read its traced claims and verdicts before quoting means |

### Before spending the single-use authorisation
1. The owner sets `authorised_total` to 200 in `reports/baseline-ledger.json` (now 0, spent 0). 160 planned, 40 left for retries.
2. `GOOGLE_API_KEY` must be set and valid. A missing key is refused without cost. An invalid key or exhausted quota stops after 3 failed calls but still uses up that total.
3. Run it where it cannot be killed by a timeout: at least 16 minutes of pacing alone (more than a 10-minute tool limit). Use the background. A killed process leaves all 200 spent and no report; the trace survives, and a resume needs a new total and the same label, input and model.
4. Daily quota: the ledger shows 170 judge requests on 2026-12-22; adding 200 stays under the 500 read on 2026-11-22 (not re-checked).

### Verdict
**PASS WITH GAPS**

No defect found that would invalidate or waste the baseline run. Technically GO once the owner authorises it, provided the command and label are written out as above. The document gaps should be fixed before archive (and the GO/NO-GO before it is presented); none needs a code change before the run. Editing `evaluation/*.py` or `tests/evaluation/judge/*.py` (for the `compare` or label findings) would change the code label, so do it before computing the label, or after the baseline and any resume. Archiving is not advisable yet because tasks 6.3 and 6.5 are open.

## Resolution by the implementing session (2026-12-22, not re-reviewed)

| Finding | Action |
|---|---|
| Budget documents | `design.md` and task 4.6 corrected; the pre-spike table is marked as historical |
| GO/NO-GO report | Rewritten (`2026-12-22-baseline-go-no-go.md`); `tool-decision.md` marked as superseded on budget and metric |
| Command | Shell stated in the development guide; literal one-line command in the GO/NO-GO, dry-run without network or authorisation |
| Code label | Recipe written in the development guide; literal label in the GO/NO-GO |
| Metric validity (atomicity, repeat noise, judge sees no question) | TD-118 item 17 |
| Comparison | Two failing tests, then `endpoint` added to the producer fields and the real/simulated label to the full report |
