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

## Risks / Trade-offs

- [Three runs estimate noise weakly] → stated in the calibration report; more runs only raise the figures; the owner decides whether to publish.
- [Noise may be so large that detection is useless] → the report shows it; no entry is published and runs stay `uncalibrated`.
- [A lost answer may be model variability] → the rule stays; calibration measures how often it happens; relaxing it is an owner decision.
- [One-pass correctness does not re-prove that the judge detects errors] → accepted by D4; the two-pass trial remains available.
- [Judge and generator are the same model (TD-118)] → unchanged.
- [Calibration needs a frozen revision for at least three days] → the fingerprint and `calibrate` refuse mixed revisions.
- [Host Python or Docker may be restricted on this machine] → never circumvented; the run is documented as a manual chain too.

## Migration Plan

No schema change and no new switch. Backend and frontend are deployed together (the assessment gains fields). Rollback: revert; result files with `absent` must be removed first, an older application refuses them.
