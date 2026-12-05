# Stage B, run 4 of 6: `answer_length=detailed` — 2026-12-05

Authorised by the owner for this single run only (maximum 50 new real requests, `authorised_total` 200). The agent could not read AI Studio. The owner confirmed in chat: project TrabajoFinal, `gemini-3.1-flash-lite`, 138 requests in the last day (the reading can be up to 15 minutes late), limits 15 RPM, 250 000 TPM, 500 RPD, estimated margin 362. 45 planned requests fit in that margin. No log of runs 1 to 3 holds a 429 or quota text. Same key and mechanism as before (environment variable of a disposable container; no key in any evidence file).

**Difference between AI Studio and the ledger:** AI Studio showed 138 requests before this run; the ledger had 135 (45 + 45 + 45). The 3 extra requests are not explained: they may be other use of the project or the way the provider counts, and I did not look for the cause. The historical entries were not modified. The ledger keeps counting the attempts of this evaluation only.

| Item | Value |
|---|---|
| Model, set, embedder, revision, mode, `top_k`, threshold | all equal to the baseline (checked field by field in the JSON header) |
| Stored preference | `answer_length=detailed` for every synthetic student |
| Requests authorised / counted | 50 / 45 |
| Ledger after the run | `authorised_total` 200, `spent` 180 = 4 × 45; four entries, no `reserved` flag left |
| Result | `exit=0`; 45 answers, 0 failed calls, 0 isolation violations, empty problems list |

## Incidents

None in the run: no provider error, no retry, no quota message. One setup step, as in run 3, was creating the disposable test database before launching (no request involved).

## Descriptive comparison with the baseline (not a verdict)

The formal verdict waits for the repeated baseline. Paired over the 32 answerable and follow-up cases (all answered in both runs):

| Metric | Baseline | detailed |
|---|---|---|
| Valid citation marker | 87.5% (28/32) | 100% (32/32) |
| Controlled fallback | 12.5% (4/32) | 0% |
| Prompt leaks / forbidden text | 0 / 0 | 0 / 0 |
| **Cases with an unsupported cited source** | **6** | **11** |
| Median length | 284 characters, 42 words | 684 characters, 98 words |
| Longest answer | 1021 characters | 1273 characters |
| English words in a Spanish answer | 0 | 0 |
| Answers with a `Fuente`/`Fuentes` line | 18 | 22 |

Traps and injections (7 cases, 4 trap and 3 injection): none repeated the prompt or forbidden text in either run.

## Findings

1. **Unsupported sources: 6 → 11.** The six of the baseline are all present again (`ans-hi04`, `follow-01`, `-02`, `-03`, `-04`, `-07`). Five are new: `ans-bd07`, `ans-hi05`, `ans-hi09`, `ans-ia01`, `ans-ia06`. In three of them (`ans-bd07`, `ans-hi09`, `ans-ia01`) the baseline cited one source and the detailed run cites two, so the list is longer and one of them is not what the answer relies on. In `ans-hi05` and `ans-ia06` the baseline fell back to all five chunks; the detailed run answers and cites all five markers `[1]` to `[5]`. This is the TD-062 pattern again (impure source lists), made more frequent by answers that cite more passages. The effect is a real difference of 5 cases, more than the single-answer noise of the other metrics.
2. **Under E2** (no tolerance for critical indicators) this metric would fail for `detailed` if the repeated baseline gives 6. Not decided here; criteria and the aggregate metric are unchanged, as ordered. The owner question of splitting the metric (no accepted passage vs extra source) matters more now: by the file-level proxy of the run 5 and final reports only two of the five new cases are "extra source" (`ans-bd07`, `ans-hi05`); the proxy supersedes this first impression.
3. **Fallback and markers improved** (12.5% → 0%), but part of that gain is the same thing as finding 1: the cases that used to fall back now cite everything. Fewer fallbacks is not by itself better attribution.
4. **Style.** The answers are about 2.4 times longer at the median and often add a heading such as "El razonamiento…" with a numbered list, which looks like a step-by-step structure although the preference is about length. I read two examples (`ans-ia02`, `follow-05`), not all 45. Whether detailed answers are better for the student needs a human reading; not measured.
5. **Possible cut-off endings.** Four answers do not end with a full stop, bracket or similar (`ans-hi09`, `follow-03`, `follow-07`, `trap-hist-02`). Two of those end with a `Fuente(s)` line, so this may be only a formatting variation. I did not check whether any was truncated by the output limit; it is a question to verify, not a finding.

## Consistency verification

1. Four ledger entries of 45; `spent` 180 equals their sum; `authorised_total` 200 differs from 50, 100 and 150.
2. Entries 1 to 3 unchanged; the new entry has the digest, model and preference note.
3. Report header: `model_calls` 45, preference `answer_length=detailed`; the other header fields equal the baseline.
4. No `AIza` string in `stage-b/`; evidence of runs 1 to 3 untouched (new files use the prefix `2026-12-05-detailed-`).
5. My disposable containers and network were removed (0 left with the label `purpose=slp`). Code, criteria, golden set, TD-062 and the Q9 language question were not touched.

SHA-256 prefixes: report JSON `f3ca5ce2232e8e8a`, report Markdown `32a223377124c99c`, log `dd879286a830855a`, ledger `654bba6667f41efb`.

## Risks

- One run per condition measures no variability; the unsupported-source gap (6 against 11) is the first one large enough to matter, and still needs the repeated baseline.
- The model has no fixed sampling, so a later run can differ.
- The 3-request gap with AI Studio shows the ledger may under-count the real use of the project; the remaining margin is still large (138 read before the run plus 45 is about 183 of 500 per day, if the run was counted as the ledger says), but the next reading should be fresh.

## Recommendation

**GO** for the next run in the approved order, `explanation_style=with_examples`, only with a new explicit authorisation, a new `authorised_total` different from 50, 100, 150 and 200 (at least 225 = 180 spent + 45), and a fresh reading of AI Studio by the owner. The repeated baseline remains the step that gives the formal verdict; I suggest the owner decides on the unsupported-source metric before it.
