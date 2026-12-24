# Design

## Context

- `backend/tests/evaluation/judge/` (standard library only, tested in CI with a fake judge) holds export, gate,
  resume, preflight, report, comparison and the RAGAS spike. `scoring.py` has the RAGAS metrics and settings as module
  constants; `spike.py` gates on faithfulness.
- `GatedTransport`, which refuses other hosts and counts each request, lives in `backend/evaluation/ragas_judge.py`.
- The exported scoring input already holds question, history, answer, blocks and reference.
- Baseline source: the 45 archived answers of 2026-12-05; 32 cases have a reference, 28 answered and 4 abstentions.
- `deepeval` 4.3.7 (PyPI and documentation read on 2026-12-23, not installed) needs Python >=3.10, depends on
  `posthog`, `opentelemetry` and `openai`, and accepts a custom judge (`DeepEvalBaseLLM`). What it does at run time is
  unverified until task 1.

## Goals / Non-Goals

**Goals:** measure correctness and detect errors; reuse harness, data and budget rules; leave one results format.

**Non-Goals:** a quality gate in CI; a service or UI; replacing RAGAS; measuring real courses.

## Decisions

### D1. Own project, shared harness
`backend/evaluation_deepeval/` with `pyproject.toml`, `uv.lock`, `Dockerfile`, `deepeval_judge.py`, `score.py` and
`verify_offline.py`. It needs no embedding model, so it does not depend on the worker image. `GatedTransport` moves to
`tests/evaluation/judge/transport.py` (imports only `httpx` and the gate) and both adapters use it. Alternative:
copy it; rejected (two places to count requests). Moving it changes the RAGAS code label: old RAGAS runs cannot be
resumed, comparisons with the baseline are unaffected.

### D2. Scoring by engine profile
`scoring.py` takes a profile (metrics, which need a reference, which drop citation markers, settings). The RAGAS
profile is today's constants, so its report header stays byte-identical. The DeepEval profile has one metric,
`correctness`.

### D3. The metric
G-Eval with committed `evaluation_steps` (no request to generate them) and parameters input, actual output, expected
output and retrieval context. Follow-ups send history plus question, as for faithfulness. Source footer and citation
markers are removed from the judged answer. The steps are part of `metric_settings`, so changing them makes reports not
comparable.

### D4. Error types with one extra structured request
G-Eval returns a score and a free-text reason only. Below `error_below` (0.8, a proposal) the adapter sends one
classification request with a closed list of types, through the same judge and gate. It is kept in the trace as its own
entry (`error_types`), and `resume.py` must carry it over. Alternatives: a DAG metric (typed verdicts, but about three
requests for every case and not the approved G-Eval); parsing the reason (unreliable).

### D5. Judge
`gemini-3.1-flash-lite`, approved on 2026-12-23 to compare with RAGAS; it judges its own answers, and every report says
so. A `DeepEvalBaseLLM` subclass over `google-genai` with `GatedTransport`, temperature 0.01, topP 0.1, safety filters
off and a 60 s timeout, as the RAGAS adapter. Library retries off (`DEEPEVAL_RETRY_MAX_ATTEMPTS=1`). Set before import:
`DEEPEVAL_TELEMETRY_OPT_OUT=1`, `DEEPEVAL_DISABLE_DOTENV=1`, `DEEPEVAL_FILE_SYSTEM=READ_ONLY`; no
`CONFIDENT_API_KEY`. Gate E3 verifies it rather than trusting the variables.

### D6. Trial and baseline are one run
All 32 cases, two passes, then 12 controls. Pass 1 of a passing trial is the baseline; the passes give the noise
figure RAGAS lacks for coverage.

| Gate | Passes when |
|---|---|
| E1 install | Locks on Python 3.12; `pip-audit` has no unfixed high or critical finding |
| E2 counting | Stand-in: every request is observed and refused at the cap |
| E3 privacy | Stand-in, no network: no other host is contacted and nothing is written outside the output |
| E4 scored | At least 30 of 32 cases in both passes |
| E5 stability | Mean absolute difference per case at most 0.15 |
| E6 detection | Every control more than 0.15 below its original |

E1 to E3 are checked before asking for a real run.

Requests: 76 correctness (32 x 2 + 12) plus at most one classification each, except the 4 abstentions, which the rule
types without a request (8 over two passes), so **144 worst case**, about 90 to 100 expected (estimate, not measured). Proposed cap and ceiling 200; preflight plans the worst case. The owner sets the cap of each
run; the free-tier limit read for KAN-5 was 500 per day.

### D7. Labels and controls are committed inputs
Owner decision of 2026-12-23, for this experimental evaluation only: the owner does not label by hand. A subagent with
a clean context labels the 32 answers from the question, the approved reference, the answer and the retrieved
fragments, reading a copy that holds no score and no control. The file states `"origin": "ai_assisted"`.

`references/v0.2-correctness-labels.json` (AI-assisted, with its origin, labeller and justifications) and `deepeval_plan_v0_2.json` (controls with their built-in type,
drafted by the assistant, approved by the owner), both outside `golden_set/`. A real run refuses inputs that differ
from them. Controls alter only answered cases labelled `correct`. The plan pins the source report name and SHA-256 and
the number of cases, so labels and controls stay bound to the answers they were given to. A request rejected with a
non-retried status is kept as lost. This also changes RAGAS, which shares the gate: such a request is asked again on
resume, no longer counts towards the stop for unusable results, and leaves the gates not measured instead of failed. A results file states `trial_passed`.

### D8. Results file
`tests/evaluation/judge/results.py` converts a scoring JSON of either engine into `quality-results` v1 (fields in the
spec). `run_id` is a hash of the source report file. Metric names: `ragas.faithfulness`, `deepeval.correctness`.
Texts and judge explanations stay in the trace. Who may read these results in a product is not decided: a dashboard is
another change with its own owner decision.

### D9. Comparison
The existing `compare` is used: same producer fields, noise passed per metric. Two engines are never compared with each
other by difference (`tool` differs); the contrast between them is a table in the decision report.

## Risks / Trade-offs

- [Judge grades itself] → stated; controls and AI-assisted labels from another model family.
- [Labels are not a human ground truth] → the contrast is agreement between two models: a disagreement cannot be
  settled by it and agreement does not show correctness; one labeller, one pass, no inter-rater measure; the labeller is
  the same model family as the assistant that built the harness and wrote the controls; its isolation is by instruction,
  checked on its transcript, not by a sandbox. No conclusion about accuracy rests on these labels.
- [Few or no `incorrect` labels, so the contrast cannot show detection] → the controls are the detection evidence.
- [Controls written by the same author as cases and references] → owner approval; limit in TD.
- [G-Eval scores in coarse steps, a 0.15 margin can flip] → two passes and per-case listing.
- [`deepeval` sends telemetry or writes files despite the settings] → E3 with `--network none`; fail means no adoption.
- [`pip-audit` of the new lock is not in CI] → run by hand, recorded as debt.
- [Injected text of the corpus reaches the judge] → structured output only; unparsable is not scored.

### D10. Failure origins are read from the fragments, not from the judge
The judge compares the answer with the reference and cannot tell why it differs. The decision report therefore reads
each affected case against its retrieved fragments, with the rule of the spec, fixed before the run. It costs no request.
The reading is done by the assistant, not by a person.

## Migration Plan

No deployment. Rollback removes `backend/evaluation_deepeval/` and the new harness modules. Runs use disposable
containers; the owner's stack (5173, 8000) and database are not used.

## Open Questions

None that changes what is built. The real run was authorised and made on 2026-12-23; its result and recommendation are in
`reports/2026-12-23-decision-report.md`. Adopting the engine is the owner's decision.
