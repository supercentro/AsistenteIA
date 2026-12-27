# Design

## Context

See `proposal.md`. Existing pieces, all reused:

- `python -m tests.evaluation` (retrieval and answers; ledger reserve and settle; no resume).
- `tests.evaluation.judge` (export, `export-results`), `evaluation/score.py` (RAGAS, `--resume`), `evaluation_deepeval/score.py` (two-pass trial that requires approved controls of one fixed source report, so it cannot score new answers).
- `tests/evaluation/retrieval_regression.py` and `app/services/rag_quality_assessment.py` (phase 1).
- Three images: backend, RAGAS and DeepEval.

Worst case per run, retries apart: 49 answers, 160 RAGAS (32 judged cases x 5), 64 DeepEval (32 scores plus at most 32 classifications): 273. The free-tier daily limit was 500 when read on 2026-11-22.

## Goals / Non-Goals

**Goals:** one command from golden set to assessed results; a cut run costs only what was missing; no request without a standing authorisation; calibration reproducible from committed files.

**Non-Goals:** see `proposal.md`, "Out of scope".

## Decisions

1. **Host orchestrator, standard library only** (`python -m tests.evaluation.pipeline`): it runs each stage with `docker run` in the image that already holds it. A single image would merge locks that are isolated on purpose. The command runner is injected, so CI tests the orchestration without Docker.
2. **Own disposable environment:** one database container and network named after the run, no published port, removed at the end, failures included. No compose file, no existing container, volume or network. The provider key is passed to a container by variable name only.
3. **Run directory** (outside the repository): `run.json` (fingerprint and stage states), answers checkpoint, scoring traces, stage ledgers, reports and result files.
4. **Budget:** a pipeline ledger with the existing rules (`budget.py`). The cap is reserved whole before the first request. Each stage gets a ledger of its own in the run directory whose total is what is left of the reservation, so the stage scripts keep their checks unchanged. After each stage the master entry is settled to the requests really made; a killed process leaves the reservation spent.
5. **Daily limit:** the operator states `--daily-limit` and `--used-today` (read in AI Studio). The run is refused when `used-today + cap` exceeds the limit. The ledger cannot see the provider counter and does not pretend to.
6. **Resume** needs a new authorisation and the same fingerprint (golden set, references, models, settings, tool versions, code revision, endpoint kind). The answers stage gains a checkpoint written after each answer; a reused answer is never asked again, abstentions included, so a resume cannot pick better answers. Only failed calls are repeated. A resume continues in the same directory: a finished stage is not run again, so the judges see a byte-identical input, and they start only when every answer was obtained.
7. **Retrieval gate:** the free retrieval check runs first. Any result other than `ok` or `review` stops the run before the first provider request; `--accept-retrieval <result>` names the one result accepted.
8. **Absent cases:** the pipeline knows the expected judged cases, so it records each absent one as `retrieved_nothing`, `answer_call_failed`, `not_reproduced` or `not_run`. `quality-results/1` gains an optional `absent` list; files without it stay valid. Only `retrieved_nothing` is observed behaviour.
9. **Expected cases:** the quality manifest lists, per golden set digest, the judged case ids. A test derives the list from the golden set, which the application does not ship.
10. **Verdict:** the report calls the application's `assess` with the published files plus the new ones, in the backend container. No third copy of the rules.
11. **DeepEval regression mode:** `score.py --regression` scores each case once with the same profile and metric settings as the trial, so the series is the same. No controls, labels or gates.
12. **Calibration:** `calibrate` reads at least three result files of the same series, revision, generator model and `configuration` digest (a second optional field of `quality-results/1`, computed by the pipeline from the golden set, references, models, retrieval settings, embedder, code files, image ids, lock files and endpoint kind). Earlier runs record none, so they are never used to calibrate; they are still compared with other runs when their series is equal, as before. Noise per metric is the largest absolute difference of one case between any two runs; the mean threshold is the largest absolute difference of a mean, over the cases paired in that pair of runs. It also reports how many cases changed between answered and abstained. It prints the entries and writes nothing into the manifest. A test recomputes every shipped entry from its `run_ids`, whose files are then shipped as runs.
13. **Offline rehearsal:** `--rehearse` runs every stage with the fake generator and a loopback judge stand-in, without network or ledger. Its results are `stand-in`: never comparable with real ones and refused by publication tests.

## Pilot run and what it changed (2026-12-26)

Run `run-1` (revision `f0f8628`, 238 requests) completed. It is kept as pilot evidence: never a reference, never a calibration input, never published quality data. It showed:

- `ans-ia06` and `ans-hi05` refused with "La información proporcionada en los documentos no contiene…", were read as answered and scored 0 on relevancy and coverage. DeepEval scored the refusal of `ans-ia06` 1.0.
- The judge returned no statement for `ans-hi04`, so faithfulness is missing and `calibrate` refuses the RAGAS result.

Over 71 distinct archived texts with a negation, the current rule recognises 46. Among the other 25 are pure refusals it misses; among the 46 are refusals followed by an explanation, which leave the means unjudged.

14. **Refusal rule `refusal-2`**, deterministic, in `judge/answers.py`, over the answer without source footer and citation markers:
    - *Opening refusal*: an optional apology, a subject that names the source, then "no" and one of the existing closed verbs. "El material" and "el contexto" name it alone; "la información", "el contenido" and "el texto" only with a qualifier of source ("proporcionado", "suministrado", "en el contexto", "en los documentos").
    - A negation that does not open like that is content and leaves the answer *answered*: "No, un índice no ordena la tabla", "El texto plano no ofrece cifrado".
    - *Abstention*: opens so, and every other sentence only states that the question cannot be answered. No contrast or restriction ("sin embargo", "pero", "aunque", "solo", "únicamente"), no further statement.
    - *Partial refusal*: opens so and says anything else. When in doubt the answer is partial, never an abstention.
    - *Answered*: everything else.

    The forms come from the corpus, not from the scores. The corpus, with the class of each text, is a committed fixture that the owner reviews. Applied to the pilot, `ans-ia06` and `ans-hi05` leave the means, which raises the relevancy and coverage means: that is why partial refusals stay inside them and a lost answer is counted for both classes.
15. **A new series.** `abstention_rule: refusal-2` and `unusable_retries: 1` enter the metric settings of both engines. Old flags are never recomputed (result files hold no text) and old and new rules are never compared.
16. **One more attempt for an unusable score.** Only when the output gives no score (nothing to judge, verdicts that do not match, a value out of range). A score, whatever its value, is never asked again. At most one attempt per case and metric; after it the gap is final, resumes included, even when the second request was lost to the provider. It never takes a request that another case of the same engine still has planned. Each attempt is counted in the ledger and listed in the report and in the result file. Attempts use the margin of the reservation and never the planned requests of a later stage; without margin none is made. Classifications are not retried.
17. **Calibration keeps its criteria.** Three or more whole runs: no absent case, no missing score. Noise and mean threshold pair a case between two runs only when it has the same class in both (answered or partial), so a change of behaviour cannot widen the accepted noise; changes are reported. Every whole run of the configuration must be among the measurement runs; the pipeline records every real run beside its ledger (`pipeline-runs.json`: state and whether each engine's result is whole), and the shipped-data test fails when a whole run of that record is left out. All metrics of a series use the same runs. A run that is whole for one engine only counts for that engine.

18. **Reference by order.** The reference of a new series is the first whole measurement run by date, per engine; nothing about its figures is read. A test fails when a shipped reference of a calibrated series is another one. Exclusions have only reasons blind to figures. Accepted cost: an unusual first run makes later differences show as `review` or lost answers; it is reported, not swapped.

Rejected: dropping the unscored case from the pairs (lets one noisy case leave the measurement), imputing a value, reusing a score of another run, retrying until a score appears.

## Risks / Trade-offs

- [A second attempt is a second sample] → blind to the value, at most one, recorded; the owner can see how often it happens.
- [A closed list will miss new wordings] → a missed one counts as answered and scores low, which shows; the list changes only with a new rule version.
- [A refusal that lists what the material does hold reads partial] → accepted: the strict side.
- [The lenient DeepEval score of the pilot is not explained] → recorded in TD-121; excluding refusals hides that one case, not the behaviour of the judge.
- [A new series has no reference until the owner picks one] → new runs read without reference, never `ok`.

- [Three runs estimate noise weakly] → stated in the calibration report; more runs only raise the figures; the owner decides whether to publish.
- [Noise may be so large that detection is useless] → the report shows it; no entry is published and runs stay `uncalibrated`.
- [A lost answer may be model variability] → the rule stays; calibration measures how often it happens; relaxing it is an owner decision.
- [One-pass correctness does not re-prove that the judge detects errors] → accepted by D4; the two-pass trial remains available.
- [Judge and generator are the same model (TD-118)] → unchanged.
- [Calibration needs a frozen revision for at least three days] → the fingerprint and `calibrate` refuse mixed revisions.
- [Host Python or Docker may be restricted on this machine] → never circumvented; the run is documented as a manual chain too.

## Migration Plan

No schema change and no new switch. Backend and frontend are deployed together (the assessment gains fields). Rollback: revert; result files with `absent` must be removed first, an older application refuses them.
