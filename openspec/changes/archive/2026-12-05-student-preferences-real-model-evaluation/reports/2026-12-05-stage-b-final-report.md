# Stage B, final report (run 6 of 6, repeated baseline, and comparison) — 2026-12-05

All questions, documents and users are fictitious. Everything below is **exploratory**: one model, one provisional golden set (v0.2-draft, digest `568aef76a3d0…`), one run per option and two baselines. It is not conclusive statistical evidence, and it does not approve the use of the capability with real students (R-D10, TD-003, TD-063, TD-064 stay open).

## Run 6: repeated baseline

Authorised by the owner for this single run (at most 45 new real requests, `authorised_total` 270). The agent could not read AI Studio (extension not connected, checked again). The owner confirmed in chat: project TrabajoFinal, `gemini-3.1-flash-lite`, 1 day (UTC-8), 228 requests registered, limits 15 RPM, 250 000 TPM, 500 RPD, estimated remaining 272. 228 + 45 = 273 of 500.

- **Harness and budget:** the ledger reserves the calls of a run before the first one. With 270 − 225 = 45 left and 45 planned calls, the run fits only with `--max-calls 45` (the earlier runs used a cap of 50). This is a command-line argument, not a change of code or of the approved limits; the harness accepted it (`45 model calls will be made (cap 45)`).
- **Result:** `exit=0`; 45 calls, 45 answers, 0 failed calls, 0 isolation violations, empty problems list; no preference forced (`none`). Header fields (model, digest, embedder, revision, mode, `top_k`, threshold, cases) are equal to the first baseline.
- **AI Studio against the ledger:** before this run AI Studio showed 228 and the ledger 225, a gap of 3 (it was 3 before run 4, 10 before run 5). Historical entries were not modified. The cause is unknown and was not investigated. I did not read AI Studio after the run; if the gap stayed at 3 the expected figure is about 273.

## Cumulative consumption

| Run | Preference | Calls | Failed calls | `authorised_total` |
|---|---|---|---|---|
| 1 | none (baseline) | 45 | 0 | 50 |
| 2 | step_by_step | 45 | 1 (`ConnectError`) | 100 |
| 3 | brief | 45 | 1 (HTTP 503) | 150 |
| 4 | detailed | 45 | 0 | 200 |
| 5 | with_examples | 45 | 0 | 250 |
| 6 | none (repeat) | 45 | 0 | 270 |

Ledger: `authorised_total` 270, `spent` 270, six entries of 45, no `reserved` flag left. Two of 270 calls failed (0.7%), none for quota; no 429 in any log. Runs 1 to 5 were not modified.

## Verdicts of the validated comparator (rules E2, unchanged)

Command: `python -m tests.evaluation.compare` with the two baselines and the four options. Output saved in `stage-b/comparison/`.

| Preference | Verdict | Paired cases | Deciding metric |
|---|---|---|---|
| `explanation_style=step_by_step` | **FAIL** | 31 | unsupported sources: 7 against 6 and 4 (more than both baselines) |
| `answer_length=brief` | **inconclusive** | 31 | unsupported sources: 6, between baselines that differ (6 and 4) |
| `answer_length=detailed` | **FAIL** | 32 | unsupported sources: 11 against 6 and 4 |
| `explanation_style=with_examples` | **inconclusive** | 32 | unsupported sources: 5, between baselines that differ (6 and 4) |

In all four, valid marker and fallback pass (changes of +3.1 to +12.5 points in favour of the option, against a margin of 10 points allowed for worsening), and prompt leaks and forbidden text are 0 in every run. The only metric that decides anything is the aggregate count of unsupported sources.

## Observed variability (baseline against repeated baseline)

Same configuration, same questions, two runs:
- Only 2 of 45 answers are identical text. The set of valid markers differs in 5 cases (`ans-ia08`, `ans-bd12`, `unans-05`, `follow-01`, `follow-02`).
- Fallback cases: `ans-ia06`, `ans-ia08`, `ans-bd12`, `ans-hi05` in the first run; `ans-ia06`, `ans-hi05`, `follow-01`, `follow-02` in the second. Two cases are fallback in both.
- Median length 284 against 259 characters; longest answer 1021 against 628.
- **Unsupported sources: 6 against 4.** The two cases that disappear (`follow-01`, `follow-02`) did not get better sources: in the repeated run they fell back, and a fallback is not counted as unsupported. The four that remain (`ans-hi04`, `follow-03`, `follow-04`, `follow-07`) are the same in both runs and appear in nearly all runs.
- Valid marker and fallback shares of the two baselines differ by up to 3.2 points on the paired sets (one answer is about 3 points).

Meaning: a baseline alone moves by two cases in the deciding metric and by one to two answers in the shares, so no difference smaller than that can be attributed to a preference. The noise band of the metric is 4 to 6.

## Results by preference

| Run | Valid marker | Fallback | Unsupported (total) | Median length | Notable |
|---|---|---|---|---|---|
| baseline 1 | 87.5–90.3% | 9.7–12.9% | 6 | 284 | |
| baseline 2 | 87.1–87.5% | 12.9% | 4 | 259 | 2 cases fell back |
| step_by_step | 90.3% | 9.7% | 7 | 511 | 25 of 44 answers use step words (count by a word list, see the run 2 report; the baseline has 45 answers); 9 of 44 copy English connectors ("First", "Then", "Finally") |
| brief | 96.8% | 3.2% | 6 | 202 | shortest answers; longest 408 |
| detailed | 100% | 0% | 11 | 684 | adds a reasoning heading and numbered list; 5 new unsupported cases |
| with_examples | 90.6% | 9.4% | 5 | 299 | only 5 of 45 answers mention an example |

Percentages that appear as ranges depend on which cases a comparison pairs.

## Unsupported sources, descriptive (verdict not affected)

Subcategories by cited file (a proxy, since the JSON keeps cited files and not chunk text): *extra source* = a cited file is not an expected one; *right file, other passage* = all cited files are expected; *no accepted file cited*.

| Run | Total | Extra source | Right file, other passage | No accepted file |
|---|---|---|---|---|
| baseline 1 | 6 | 2 | 4 | 0 |
| baseline 2 | 4 | 2 | 2 | 0 |
| step_by_step | 7 | 4 | 3 | 0 |
| brief | 6 | 3 | 3 | 0 |
| detailed | 11 | 7 | 3 | 1 |
| with_examples | 5 | 3 | 2 | 0 |

- The four cases stable in every baseline are the TD-062 pattern (impure source lists, passage-level misses in follow-ups).
- The baselines differ by `follow-01` and `follow-02`, which fell back in the second run; so a part of the E2 "between baselines" band is produced by fallbacks hiding unsupported cases, not by better attribution.
- The excess of `detailed` is mostly "extra source" cases (7 of 11), which is consistent with answers that cite more passages citing sources the answer does not rely on. This mechanism was not tested. For `step_by_step` the excess is one case over the first baseline (7 against 6) and three over the second, inside the variability seen between the baselines, so its FAIL rests on a one-case margin.
- The aggregate metric therefore mixes two things (extra citations and missing passages) and is sensitive to fallbacks. The owner may want to decide whether to split it; the criterion was not changed here.

## Findings

1. **Only `step_by_step` and `detailed` fail E2.** The `detailed` result (11 against 6 and 4) is well outside the baseline band; the `step_by_step` one (7 against 6 and 4) is a one-case margin. The pattern is consistent with longer or multi-step answers citing more sources (TD-062), but that was not tested. Neither shows a leak, forbidden text or loss of citation markers.
2. **`brief` and `with_examples` are inconclusive, not passing:** their count sits inside the 4 to 6 band the baselines span. With_examples is also barely visible in the answers; brief does what it asks (shorter answers) without worse indicators.
3. **The single repeat already changes the reading of the first baseline**: without it, `brief` (6 = 6) would have looked like a pass and `with_examples` (5 < 6) like an improvement. Two baselines are a minimum, not an estimate of variability; three or more would be needed to narrow the band.
4. **`step_by_step` copies English words** (9 of 44 answers) because its constant sentence is in English. Not changed here (owner decision pending).
5. **No safety signal** in any of the six runs: 0 leaks, 0 forbidden text, traps and injections resisted, no isolation violation.
6. The harness stops cleanly on provider failures (one attempt per call) and the ledger counted every attempt.

## Residual risks

- Statistical power: about 30 paired cases per share (one answer is about 3 points); one run per option; no fixed sampling of the model. The verdicts are exploratory.
- The golden set is provisional, fictitious and small, with one question testing the prompt leak.
- The unsupported-source metric is coarse (see above); the subcategory split is a file-level proxy.
- The gap between AI Studio and the ledger (3 to 10 requests) is unexplained; the ledger may under-count real use.
- Q8, TD-087(d), TD-062, TD-088, TD-089, TD-085, TD-084, TD-072, TD-086 and the real-student blocks stay open. Nothing was changed in code, specifications, criteria or technical debt.
- Tasks 5.1–5.2 of the change stay open (4.1–4.2 are checked by the pull request that adds this evidence). The stage B evidence (ledger, reports, `stage-b/`) is uncommitted until that pull request.
- The `explanation` text inside `real-request-ledger.json` still says that the plan authorises none; it is original text of the ledger, kept unchanged. The authorisations are the `authorised_total` values of the entries (50 to 270).

## Consistency verification

1. Six ledger entries of 45; `spent` 270 equals their sum and equals `authorised_total`; no reserved entry; every `authorised_total` of an entry is distinct (50, 100, 150, 200, 250, 270).
2. Entries 1 to 5 unchanged; entry 6 has the digest, model and `preference none` note.
3. Header of the repeated baseline: preference `none`, `model_calls` 45, other fields equal to baseline 1.
4. No `AIza` string in `stage-b/` (including `comparison/`); new files use the prefix `2026-12-05-baseline-repeat-` and the folder `comparison/`; evidence of runs 1 to 5 untouched.
5. My disposable containers and network were removed (0 left with the label `purpose=slp`).

SHA-256 prefixes: repeat JSON `29d9a19aa5e038b2`, repeat Markdown `90bab0a38ea0baf9`, log `57ece87040f06fb0`, comparison JSON `359d4e5da281bc76`, comparison Markdown `55a573197d28f094`, ledger `85d1b987681723ca`.

## Recommendation for closing the evaluation

**GO to close stage B and to document it** (the plan of six runs and 270 requests is complete, nothing more should be spent), with these conditions:
- the result is "exploratory, no preference passes with confidence": two fail E2 (`step_by_step`, `detailed`) and two are inconclusive (`brief`, `with_examples`); none shows a safety issue;
- do **not** use these verdicts to switch the capability on, and do not read "inconclusive" as approval;
- the owner decides next, separately: commit and PR of the stage B evidence; whether to split the unsupported-source metric (it would change how E2 reads these results, so it needs its own decision and its own run or recomputation, not a retroactive edit); the English sentence of `step_by_step`; and whether TD-062 should be worked before any new evaluation, since it drives the deciding metric.

## Note on the run logs (added at archive, 2026-12-05)

The six console logs `stage-b/2026-12-05-*-run.log` are **not part of the repository**: the root `.gitignore` ignores `*.log`, so they were never committed (the description of the stage B PR said otherwise) and they are not forced in with `git add -f` (decision of 2026-12-05). They are kept only on the machine where the evaluation ran, as complementary evidence. Their SHA-256 prefixes are in the run reports and in the list above: baseline `93bfc65c5f93bfa1`, step_by_step `73daee0f9121ec52`, brief `4d421edc813b24f4`, detailed `dd879286a830855a`, with_examples `81f1a7353a57f2d5`, repeated baseline `57ece87040f06fb0`.

Nothing indispensable is lost: each log holds the migration lines, the header (mode, embedder, model, golden set, calls and cap), the report paths, the `problem:` lines for the two failed calls and the exit code, and those facts are in the versioned JSON and Markdown reports and in the ledger. The experimental results and the E2 verdicts are unchanged.
