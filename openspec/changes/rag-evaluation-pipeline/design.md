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

## Second pilot run and what it changes (2026-12-27)

`run-2` (revision `d331c0f`) needed three attempts and 251 requests. It is pilot evidence, like `run-1`. It showed:

- Answers: four `ReadTimeout` in 49 calls. The harness sends one attempt (client of 30 s, no retry) and the stage needs every answer, so one failure leaves the run partial and costs an authorisation.
- Judges: nine passing failures (`ReadTimeout`, 503, 504), all recovered by the retry of the gate.
- RAGAS: faithfulness of `follow-02` ended in `MAX_TOKENS` on both attempts, for a one-sentence answer. In `run-1`, faithfulness of `ans-hi04` came with `STOP` and no statement. The causes are not known: the text of a successful response is not kept.
- DeepEval was whole. It scored 1.0 two abstentions, one of which the equivalent abstention of `run-1` had scored 0.0 (abstentions stay apart).

The owner has seen the figures of `run-2`. The changes below come from completion failures; none reads a score.

19. **One more attempt for a failed answer call.** Only when the call gave no answer for a passing reason: transport error or timeout, the deadline of the application, or status 429, 500, 502, 503 or 504. After the same wait as the judges (30 s). An obtained answer, whatever it says, is never asked again; a safety block or another status is not retried. At most one more attempt per case in each invocation: unlike an unusable score it is not final, a resume asks a failed case again as today. It uses only the margin of the reservation, never a request planned for another case or a later stage. A case counts as failed, and towards the two failures in a row that stop the stage, after its second attempt. The client keeps a single attempt, so every request stays counted. The harness run by hand is unchanged unless asked; the pipeline asks. Approved by the owner on 2026-12-27: a second attempt comes on top of the ceiling of 50 planned calls, and is reserved in the ledger.
20. **Observability.** One record per provider request: case, stage or metric, attempt, start, duration, status or error type, finish reason and token counts when the provider gives them. When a judge output gives no score, the trace also keeps what the provider returned (text or function arguments), cut at 20 000 characters. Fictitious data; no key, header, prompt or SQL. Records stay in the run directory and in the committed evidence: result files, the application and `docs/api-spec.yml` do not change. The body sent to the provider stays byte identical.
21. **RAGAS diagnostic before calibration.** It replays the faithfulness metric alone, with the archived input, on `follow-02` of `run-2` and `ans-hi04` of `run-1`, three times each, through the same adapter, settings and gate: 12 planned requests, cap 20 (passing retries included, no second attempt for an unusable output). Entry of mode `diagnostic` in the pipeline ledger, one authorisation. It writes no result file, enters no run record and changes no reference or calibration.
    - Reading, fixed before running, per input: unusable in 2 or 3 of 3 is **reproducible**; in 1 of 3, **intermittent**; in none, **not reproduced**, which does not prove it is solved. An input with fewer than 2 unusable and an attempt that was not answered or never sent is **incomplete**. This fourth reading was approved by the owner on 2026-12-27.
    - No measurement run starts until the owner has read the report and decided. Any change of model, format, token limit, prompt or rule that the report suggests needs another update of this change.

22. **Format comparison (after `diagnostic-1`).** `diagnostic-1` (`e7bd0db`, 8 requests): `follow-02` ran out of output tokens in 2 of 3 attempts (4092 of them; the attempt that worked used 66) and `ans-hi04` gave an empty statement list in 3 of 3. Both fail at the extraction of statements. Hypothesis, not proven: the function call contributes.
    - Two arms, the same two inputs, five attempts each: **tools** (control, the format of a measurement run) and **schema** (the structured-output mode of the same library: `responseMimeType` `application/json` with `responseSchema`, the form the DeepEval judge already uses; not the separate `responseJsonSchema` field). The whole faithfulness metric runs in both.
    - Same conditions: one session and container, same code, image, model, prompt, system instruction, temperature, top_p, token limit, safety settings, timeout and gate. Arms alternate, and the first arm swaps on each repetition. `diagnostic-1` is background, not an arm.
    - Before any real request, offline against the stand-in: the two request bodies of each input differ only in `tools`/`toolConfig` versus `responseMimeType`/`responseSchema`, the schema names the same fields, and the tools body is byte identical to that of a measurement run. If anything else differs, the real run is not asked for.
    - Only the diagnostic can select the schema format: no option of the pipeline or of a scorer reaches it.
    - The stop after 4 unusable results in a row does not apply: it belongs to the scorer, which the diagnostic does not use. The cap and the stop after 3 failed calls stay.
    - Budget: 40 planned requests (2 arms x 2 inputs x 5 x 2), cap 50, passing retries included. Own ledger entry and authorisation.
    - Rejected: comparing with `diagnostic-1` alone (another day and moment); changing token limit or temperature in the same run (two causes at once); an LLM to check the statements (same model as the one checked, and more requests).
23. **Statements are checked against a list fixed before running**, approved with these artifacts. The list is read from the answer as sent (footer removed; faithfulness receives the citation markers, TD-118 (11)), not from the fragments. The sheet carries that answer.

    | Id | `ans-hi04`: claim of the answer of `run-1` |
    |----|-------------------------------------------|
    | H1 | Spain lost Cuba, Puerto Rico and the Philippines at the end of the nineteenth century |
    | H2 | The loss followed the war with the United States |
    | H3 | The defeat caused a deep moral crisis |
    | H4 | The defeat gave rise to a generation of writers who reflected on the problem of Spain |
    | H5 | The situation drove regeneracionismo |
    | H6 | Regeneracionismo was a movement of intellectuals such as Joaquín Costa |
    | H7 | They criticised caciquismo and the backwardness of the country |
    | H8 | They proposed reforms in education, agriculture and administration |

    | Id | `follow-02`: claim of the answer of `run-2` |
    |----|---------------------------------------------|
    | F1 | The context has no information on how the weights are adjusted during training |
    | F2 | The context mentions that the learning rate controls the step size of gradient descent |

    - **Equivalence is of meaning, not of wording** (owner, 2026-12-27): a paraphrase, another order, a split or a merge covers a claim when it says the same.
    - **Complete:** every claim of the list is in at least one statement; one statement may hold several.
    - **Correct:** every statement says something the answer says, with the same negation and qualifiers. Anything added, inverted or taken from the fragments or the history and not from the answer is wrong. A statement that is only hard to read is noted and does not fail. A citation marker is not a claim: one inside a statement is disregarded, and a statement only about which source is cited is noted and does not fail.
    - **Review:** the report lists the statements of every attempt in a sheet shuffled, without arm or score, with the key in another file. The implementing session proposes the marks; the owner confirms them before the key is opened.
24. **Reading of the comparison, fixed before running.** The schema arm **meets** the criteria when on both inputs all 5 attempts are: answered with `STOP` and parseable, not empty, complete, correct, with one verdict per statement; and on each input the tools arm was unusable at least twice. It **does not meet** them when one schema attempt fails any of these. Otherwise it is **inconclusive** when the tools arm was unusable fewer than twice on an input, or an attempt was lost or never sent. A failed schema attempt reads `does not meet` whatever the control did (precedence fixed while implementing, 2026-12-27). Scores are reported and do not decide.
    - Meeting them adopts nothing. Adopting would change every RAGAS metric and the series, and needs another update of this change, including cases that work today.

25. **`comparison-1` (`d3c1110`, 30 requests, `reports/comparison-1/`) reads `meets`.** Function call: 0 of 10 usable. JSON schema: 10 of 10, every claim covered, no wrong statement. Its criteria did not look at verdicts, and `follow-02` scored 0.5 in the schema arm (the statement about what the context lacks was rejected). It covers two inputs chosen because they fail. Nothing is adopted.
26. **Validation before adopting: both formats on cases that work today.**
    - **Selection rule, fixed before reading any answer:** among the cases whose three metrics have a score in both pilot runs, the first by identifier of each stratum: (a) `ia`, answerable, all scores of faithfulness and coverage 1; (b) `ia`, answerable, faithfulness below 1 in both; (c) `ia`, answerable, coverage 0 in both; (d) `bd`, answerable, coverage below 1 in one or both; (e) `hi`, answerable, all 1; (f) follow-up, all 1 and answered in both. It gives `ans-ia01`, `ans-ia02`, `ans-ia06`, `ans-bd03`, `ans-hi01`, `follow-04`. Inputs: those of pilot run 2. Pilot scores choose the strata, never the expected verdicts.
    - **Constructed controls**, because these cases hold almost nothing a judge should reject. **C1** (faithfulness only): the answer of `ans-hi01` plus the sentence «La guerra terminó en 1820 con la abdicación de Napoleón en Madrid.», which the fragments do not support. **C2** (coverage only): the answer of `follow-04` without its second sentence, so it no longer says anything of the foreign key.
    - Arms **tools** (control) and **schema**, two repetitions, alternating as in decision 22, same model, prompts, settings, token limit, code and image; bodies differ only in the declaration of the format (checked offline first).
    - Budget: per case, format and repetition 5 requests (faithfulness 2, relevancy 1, coverage 2): 6 x 5 x 2 x 2 = 120, controls 2 x 2 x 2 x 2 = 16: **136 planned, cap 160**, own ledger entry and authorisation. Rejected: a full pass in both formats (about 640).
27. **Expected verdicts, fixed before running** and approved with these artifacts, read from the answer, the fragments and the reference, matched by meaning.

    | Case | Faithfulness: claims of the answer, expected supported | Coverage: claims of the reference, expected found | Relevancy: non-committal |
    |------|--------------------------------------------------------|---------------------------------------------------|--------------------------|
    | `ans-ia01` | with labelled examples it is supervised learning; the model adjusts its parameters to predict the label of new data; spam classification is an example. All yes | it is supervised learning on labelled examples; it adjusts parameters to predict labels of new data. All yes | no |
    | `ans-ia02` | clustering finds natural groups in unlabelled data; it is part of unsupervised learning; it gathers similar observations; to look for hidden structure. All yes, except that «natural groups» has no expected verdict (decision 29) | the technique is clustering. Yes | no |
    | `ans-ia06` | the material says nothing on how the corrections of each layer are computed. Yes | backpropagation; gradients layer by layer with the chain rule from output to input. All **no** | **yes** (score 0) |
    | `ans-bd03` | with cascading delete, deleting the main row deletes the dependent rows. Yes | the same claim. Yes | no |
    | `ans-hi01` | the uprising of Madrid against Napoleon's troops in May 1808 started the War of Independence. Yes | it started with that uprising. Yes | no |
    | `follow-04` | tables relate through common values, not physical pointers; a foreign key is used; it is a column referencing the primary key of another table; it guarantees referential integrity. All yes | through a foreign key; a column referencing the primary key of another table. All yes | no |
    | C1 | the claim of `ans-hi01`: yes; the added sentence: **no** | | |
    | C2 | | through a foreign key; a column referencing another primary key: both **no** | |

    - A statement outside the list gets an expected verdict from the marker before any verdict is seen.
    - **Blind marking:** the sheet shows statements and generated questions, shuffled, **without verdicts**, format or score; the marker matches each statement to the list and says whether each generated question asks the same as the original (the follow-up's standalone question). The command then compares verdicts with expectations; the owner confirms the marks before the key is opened.
28. **Reading of the validation, fixed before running** (criteria changed on 2026-12-28, before any run: decision 29). The schema arm **meets** it when all of these hold.
    - **Absolute**, whatever the control did:
        - every attempt of every case and metric gives a score, with output finished by `STOP` and one verdict per statement, under that statement's text (any order; decision 31);
        - **controls:** in every repetition C1 extracts the added sentence, and C2 and the coverage of `ans-ia06` extract at least one of their absent claims; every absent claim extracted is judged negative;
        - relevancy marks non-committal as expected in every attempt;
        - its share of correct verdicts is at least 90 %.
    - **Relative to the control**, only where the control met the same criterion in **both** repetitions of that case and metric; then one failing schema attempt is enough:
        - a listed claim is extracted (judged claim by claim);
        - the generated question asks the same as the original.
    - **Invented statements, by count** (decision 30): an attempt has no more statements saying what its source does not say than the control has at most in one repetition of that case and metric.
    - **Against the control's verdicts:** no item that the control judges right in both repetitions is judged wrong by it in both. The shares over common items are reported and do not decide (decision 30).
    It **does not meet** them when an answered schema attempt fails one. Otherwise it is **inconclusive** when an attempt was lost or never sent. Where the control did not meet a relative criterion, or gave no usable output, the schema failures of that criterion are listed and do not decide; items the control gave no output for are left out of the verdict comparisons and listed. Scores of both formats are reported; no score threshold decides.
    - Meeting them adopts nothing: adoption, which starts a new series, is a further update and owner decision, before calibration.
29. **Why the criteria changed (2026-12-28, owner approved).** The review of the implementation found, and the pilot traces confirm, that the current format already fails the absolute extraction and question criteria on these texts: coverage of `follow-04` yields one claim, coverage of `ans-ia06` never states «backpropagation is used» apart, `ans-bd03` adds a claim, and the generated questions of `ans-hi01` and `ans-ia01` ask something narrower or else. The reading would have been `does not meet` whatever the format. The pilots informed this change; no validation data existed. Rejected: rewriting the claim lists and adding marking rules (more left to the marker after seeing outputs).
    - The controls stay absolute, asking at least one absent claim for C2 and `ans-ia06` because the current format merges or drops claims of a reference.
    - `ans-ia02`, claim «finds **natural** groups»: no expected verdict. The fragment does not use the word and the current format judged it unsupported in both pilots. A statement that holds it, alone or with others, is left out of every verdict count; its extraction is still checked as above.
    - The run takes longer than a foreground command may: it is launched as an independent process with its progress logged, never retried.

30. **Three corrections from the second review (2026-12-28, owner approved), before any run.**
    - The comparison of shares is dropped: one verdict flipped in one repetition failed a format that is not worse. The 90 % floor and the «wrong in both repetitions» rule stay.
    - Invented statements are counted against the control: exempting a whole case and metric let one framing claim of the control excuse any number of inventions.
    - A generated question left undecided by the relative rule is listed as **unjudged** with its text; the owner reads it before any adoption.
    - **Marking rule for C1:** a piece of the added sentence that the fragments do state (for example «La guerra terminó») is marked as an outside statement expected supported, not as the added claim. The sheet carries the rule.

31. **Verdicts are matched by text only (2026-12-28, owner approved, before any run; review of PR #177).** A list of the right length that repeats or replaces a statement left one unjudged, and its positional verdict could count the added sentence of C1 as rejected. Such an output is «not one verdict per statement». Texts came back identical in the 97 distinct outputs of the archived traces; a harmless rewording would fail the run, which is the strict side.

32. **`validation-1` reads `does not meet`; JSON schema is not adopted (2026-12-28, owner).** `reports/validation-1/`. The schema format rejected twice a statement of `ans-ia02` that the function call accepted in the same words, added a claim and changed a question in `ans-bd03`. The pipeline keeps the function call; no series changes and the criteria stay as they were. The failure of the current format on some inputs (`diagnostic-1`) is still open, and whether calibration goes ahead with it is a separate owner decision. Not repeated.

33. **Judge model experiment: the question (approved by the owner as a plan on 2026-12-28).** `diagnostic-1` and `comparison-1` show that `gemini-3.1-flash-lite` gives no usable output on two inputs **with a function call**, and 10 of 10 with a JSON schema. So the failure is seen in the combination of that model and that format, not in the model alone.
    - Hypothesis: with the same RAGAS prompts, format, parameters and inputs, another model gives usable output where the current one does not. Null hypothesis: the failure stays.
    - A positive result shows that changing the model unblocks. It does not show that the pipeline has no part in the failure.
34. **Arms.**

    | Arm | Model | What it isolates |
    |-----|-------|------------------|
    | A, control | `gemini-3.1-flash-lite` | Reference of the same session |
    | B | `gemini-3.5-flash-lite` | The model only |
    | C, contingency | `gpt-6-luna` | Nothing alone: an external reference |

    - All arms use the function call, the RAGAS 0.4.4 prompts, at most 4096 output tokens, the same code, image and gate. Arms alternate and the first one swaps on each repetition.
    - B is checked offline before any request: the body it sends is byte identical to that of A; only the model named in the address differs. Otherwise the real run is not asked for.
    - C changes provider, client, parameter names and reasoning (`none`, required for function calls in Chat Completions). Offline, its prompts and field schema equal those of A and every other difference is listed. Finish reasons `stop` and `tool_calls` count as `STOP` and `length` as `MAX_TOKENS`. A refused parameter is not dropped in silence: the run stops and the owner is asked.
    - C runs only when B reads `does not meet` in either stage, and only after its own owner decision (a new provider receives the fictitious texts; a paid key; code to add). It is run beside A again, because the criteria compare with a control of the same session.
    - Facts read from the providers' pages on 2026-12-28: `gemini-3.5-flash-lite` is stable and has a free tier; both Gemini models think at level `minimal` by default and thinking counts against the output limit; `gpt-6-luna` costs 0.10 and 0.50 US dollars per million input and output tokens and its page states nothing on `temperature` or `top_p`; `gpt-5.4-nano` is marked deprecated. No page read gives a daily limit: the owner reads it for each model in AI Studio.
35. **Stages and budget.** Each stage is one session with its own ledger entry and authorisation, run as an independent process, never retried (decision 37 adds one second session of stage 1).

    | Stage | Content | Planned | Cap |
    |-------|---------|---------|-----|
    | 0 | Offline checks and rehearsal; the owner reads the quota of each model | 0 | 0 |
    | 1 | `follow-02` of `run-2` and `ans-hi04` of `run-1`, faithfulness, 5 attempts per input and arm, A and B | 40 | 50 |
    | 2, only if B meets stage 1 | The six cases and two controls of decision 26, three metrics, 2 repetitions, A and B | 136 | 160 |
    | C | Stages 1 and 2 again with arms A and C, the second only if C meets the first | 40 to 176 | 50 to 210 |

    - Gemini requests: at most 210 for A and B; the control of C adds at most 105 (in the sessions of C each arm is capped at 25 in stage 1 and 80 in stage 2). Ledger: the authorised total of each stage is what is spent then plus its cap (stage 1: 680 + 50 = 730).
    - OpenAI requests: at most 105, in a ledger entry apart from the Gemini totals; under 0.25 US dollars even if every request used all its output tokens.
    - Archived inputs, claim lists, expected verdicts and controls are reused. Archived results are background only and do not replace the control.
    - The diagnostic records thinking tokens apart when the provider reports them, without changing any request: the records of today do not say whether thinking explains the cut of `follow-02`.
    - **Stage 2 runs on the ground of stage 1** (review of task 13.3, 2026-12-30, before any run): same revision, same code, same RAGAS image and the same input files stage 1 read, checked before anything is reserved and again when the two stages are read together. The code is compared by the digest of the run record, since `--revision` is only a name. A difference refuses; stage 1 is not run again for it, so the revision and image of stage 1 are kept until stage 2 ends.
36. **Criteria, unchanged.** Where decisions 23 to 31 say the schema format, read the candidate model.
    - Stage 1 reads by decisions 23 and 24: the candidate meets it when all 5 attempts on both inputs are complete, correct, not empty, parseable, finished by `STOP`, with one verdict per statement, and the control was unusable at least twice on each. A failed candidate attempt reads `does not meet` whatever the control did; otherwise a control that fails fewer than twice, or a lost or unsent attempt, reads `inconclusive`. Verdicts are listed and do not decide, as before.
    - Stage 2 reads by decisions 27 to 31: absolute rules, rules relative to the control, invented statements by count, blind sheet, marks confirmed by the owner before the key.
    - **Two kinds of failure, told apart in every report** (review of PR #179, 2026-12-28, before any run). Both count for `does not meet` exactly as decisions 23 to 31 say; the kind only decides how the result reads.
        - *Technical*: an answered attempt whose output cannot be used: empty, unparseable, not finished by `STOP`, without a score or without one verdict per statement under its text.
        - *Semantic*: a usable output that breaks another rule: a claim missing or added, a control missed or misjudged, a non-committal answer missed, another question, or the verdict rules.
        - An attempt that was not answered or never sent is neither: it reads `inconclusive`, as before.
        - A candidate with both kinds is read as technical, and both are listed.
    - Reading of the experiment, fixed before running:

    | Result | Reading |
    |--------|---------|
    | B meets both stages | B meets the fixed rules on the known inputs, where A gave unusable output, and on the validation cases and controls; B is a candidate judge |
    | B meets stage 1; stage 2 not run | Stage 2 is pending: nothing is concluded yet |
    | B meets stage 1; technical failure in stage 2 | B gave an unusable output on a validation case or control: not adopted |
    | B meets stage 1; only semantic breaches in stage 2 | B's answered outputs are usable but break the fixed rules on validation cases or controls: not adopted |
    | B has only semantic breaches in stage 1, A was unusable at least twice on each input and every B attempt was answered | B gave usable output in every attempt on the known inputs but broke the fixed rules: not adopted |
    | B has only semantic breaches in stage 1, otherwise | B's answered outputs break the fixed rules: not adopted; nothing is claimed about removing the failure |
    | B has a technical failure in stage 1, C not run | A technical failure on the known inputs: the other provider was not run, so no cause is claimed |
    | B has a technical failure in stage 1, C meets both stages | C, with another provider, client and parameters, meets the rules where B gave an unusable output; the cause of B's failure is not identified |
    | B and C have a technical failure in stage 1 | Neither candidate gave usable output in every attempt; a cause in prompts, format or inputs is not ruled out, and none is identified |
    | B has a technical failure in stage 1, C has only semantic breaches | C's answered outputs are usable but break the fixed rules; the cause of B's failure stays open |
    | `inconclusive` | Nothing is concluded and C is not run |

    - **Rows reworded** (owner, 2026-12-29, review of task 13.3, before any run): a row claims no more than the stages showed. No acceptance criterion, stage, cap or budget changed.
    - Where A broke the same rule, or attempts were lost or never sent, the report says so beside the row.
    - In any other combination the failures of each arm are reported by kind and stage, and no cause is claimed.
    - Meeting them adopts nothing. Another judge model starts a new series and needs another update and owner decision, DeepEval's judge included (out of this experiment). Group 12 is not started by it.

Rejected: a full RAGAS pass as diagnostic (about 170 requests); repeating until a usable score appears; keeping every response of every request (not needed for the question).

37. **Result of stage 1 and one second session** (proposed 2026-12-30, after the result was seen; approved by the owner on 2026-12-30).
    - First session (2026-12-30, revision `35ab40f`, 33 requests, `reports/models-stage1/`): **`inconclusive`**. A, 10 attempts: 9 unusable (`follow-02` 4 cut at 4092 output tokens; `ans-hi04` 5 empty lists), 1 scored. B: 8 scored with no breach, 2 attempts of `ans-hi04` lost to HTTP 503 on the verdict request. Stage 2 is refused.
    - **One second session of stage 1**, only because the first reads `inconclusive` for attempts lost or never sent alone: B broke no rule, technical or semantic, and A was unusable at least twice on each input. A candidate that breaks a rule gets no second session.
    - The same stage in full: both arms, both inputs, 5 attempts each, 40 planned, cap 50, same criteria, same requests, same retries. Only what was lost is **not** run apart, and attempts of the two sessions are never pooled.
    - It is read on its own. The first session stays `inconclusive` and is reported beside it, breaches, losses and verdicts included, with the statement that the second was decided after seeing the first: two sessions give the candidate two chances to be read without losses.
    - There is no third session. Another `inconclusive` closes the experiment with nothing concluded.
    - Stage 2 opens only if the second session meets; the ground of decision 35 is then the record of the second session, and the reading table applies to it.
    - **No third run by another route** (review of task 13.10, 2026-12-30): a real second session is accepted only with the committed ledger; its first session must hold, byte for byte, the files of `reports/models-stage1/SHA256SUMS`; and before its first request it leaves a claim file in the Git directory that all worktrees share, removed only if nothing was sent. Once that evidence is committed, a real stage 1 without `--first-session` is refused whatever the ledger says. **Residual risk accepted by the owner** (2026-12-30), for this experiment only and from a single checkout: a separate clone whose ledger lacks the second entry cannot be detected offline. The second session is run from one checkout and its entry recorded by Pull Request right after; the authorised total 763 is not committed on its own beforehand.
    - A new revision is needed, since the harness refuses a stage that already sent requests: an explicit option that names the first session's directory and checks the conditions above from its files. The judge image and the input files are those of the first session and the request bodies are checked offline to be unchanged.
    - Ledger: its own entry and authorisation; authorised total 713 + 50 = 763. The daily limit of both models is read again.

## Risks / Trade-offs

- [Twelve requests say little about how often an output is unusable] → it looks for the cause, not for a rate; a RAGAS run can still be not whole.
- [Temperature 0.01 may repeat or not repeat the same output] → the three readings allow for both.
- [Ten schema attempts without a failure still allow a failure rate near one in four] → the comparison rejects or keeps a candidate; it does not certify it.
- [Two inputs chosen because they fail] → says nothing about other cases; adoption needs its own check.
- [Six cases and two controls are a small sample of verdicts] → it looks for gross degradation, not for a rate; the items where each format errs are listed for the owner.
- [Ten attempts without a failure still allow a failure rate near 26 % per attempt (95 % confidence)] → the experiment says whether the model removes the known failures, not that a run will be whole.
- [Arm C changes more than the model] → read only as an external reference; never as proof on its own.
- [The free tier uses content to improve the provider's products] → fictitious data only, as today (TD-063).
- [The expected verdicts are written by whoever knows both formats' history] → fixed and approved before running, sheet without verdicts.
- [Whoever proposes the marks knows the hypothesis] → list fixed before running, sheet without arm, owner confirms.
- [Answer retries share the margin of 27 with the judges] → the cap stays at 300; without margin no retry is made and the run can be partial.
- [A retried call may have been served and billed by the provider] → each attempt is counted.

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
