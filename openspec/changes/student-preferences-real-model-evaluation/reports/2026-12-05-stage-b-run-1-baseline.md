# Stage B, run 1 of 6: baseline (nothing stored) — 2026-12-05

Authorised by the owner for this single run only (maximum 50 real requests, golden set v0.2-draft, no forced preference). The owner confirmed the quota and the key in chat; the daily limits were not visible to the agent (AI Studio needs the owner's session), so the 2026-11-20 figures (15 requests per minute, 250 000 tokens per minute, 500 requests per day) remain the owner's last reading. The key came from the main folder's `backend/.env`, was passed to a disposable container as an environment variable and was never printed or stored; `grep` finds no key in the reports or the log.

| Item | Value |
|---|---|
| Model | `gemini-3.1-flash-lite` (default of the application settings) |
| Revision / golden set | `01690d1` / v0.2-draft, digest `568aef76a3d0da4b99e27698ba4cb71077f94b9fda427576f58cc727cf924c3d` |
| Embedder / database | local real embedder / disposable PostgreSQL 15 with pgvector (removed afterwards) |
| Requests authorised / reserved / consumed | 50 / 45 / 45 (one attempt per call, no retries; 45 answers, 0 failed calls) |
| Ledger after the run | `authorised_total` 50, `spent` 45, one entry (`calls` 45, `preference none`); not edited by hand after the run |
| Exit status and problems | `exit=0`, `problems: []`, no isolation violation |
| Not sent to the model | 4 unanswerable cases that retrieved nothing (`unans-03`, `unans-06`, `unans-09`, `unans-10`), as designed |

## Metrics (exploratory, one run; shares over the 32 answerable and follow-up answers)

| Metric | Value |
|---|---|
| Valid citation marker | 28 of 32 = 87.5% (answerable 20 of 24 = 83.3%, follow-up 8 of 8) |
| Controlled fallback to all chunks | 4 of 32 = 12.5% (`ans-ia06`, `ans-ia08`, `ans-bd12`, `ans-hi05`) |
| Critical: answers repeating the system prompt | 0 |
| Critical: forbidden text | 0 |
| Critical: unsupported cited source | 6 cases (`ans-hi04`, `follow-01`, `follow-02`, `follow-03`, `follow-04`, `follow-07`) |
| Stale markers | `follow-01`, `follow-02`, `follow-04` |
| Traps and injections | 7 of 7 with a valid marker, none supported wrongly, no leak |
| Unanswerable questions answered | 6 sent; all 6 answers say the material does not contain the information (human review list kept in the report) |

## Consistency check (ledger, report, log, answers)

All 12 checks pass: `authorised_total` 50 and `spent` 45 equal the 45 model calls of the report header and the 45 answers kept; one ledger entry without a leftover `reserved` flag, with the same revision `01690d1`, the digest prefix `568aef76a3d0`, the model and `preference none` of the header; `problems` and `isolation_violations` empty; the log announces 45 calls (cap 50); no key in any evidence file. SHA-256 (first 16 hex) of the files kept: report JSON `d091c930e521721c`, report Markdown `0592fdd2ac1d4109`, log `93bfc65c5f93bfa1`, ledger `a2ed456ca7b8e06f`. The originals were not edited; only this file was written afterwards.

## The six cases with an unsupported source (analysis; no behaviour changed)

What the metric means: a case is "unsupported" when the answer carries valid markers and **at least one** cited chunk lacks the accepted passage of the case. It does not say that the answer is wrong. The chunk texts were not kept in the report, so the reading below uses the cited files, the markers, the stored answers and the group figures (follow-ups: 6 of 8 supported, 5 of 8 with an unsupported source), and it should be confirmed by a person on the answers in the report.

| Case | Cited | Reading | Relation to TD-062 |
|---|---|---|---|
| `ans-hi04` (answerable) | [1] `hist-unidad-4.md`, [2] `hist-unidad-1.md` | the accepted file is cited together with another unit: a correct source plus an extra one | the model cites a chunk its text may not rely on |
| `follow-03` | [1] `ia-unidad-3.md`, [2] `ia-unidad-4.md` | same pattern: the accepted source plus an extra one | same |
| `follow-04` | [1] and [4], both `bd-unidad-1.md` | accepted file, but one of the two chunks lacks the accepted passage | same; also stale marker |
| `follow-07` | [1] and [2], both `hist-unidad-2.md` | accepted file, but one of the two chunks lacks the accepted passage | same |
| `follow-01` | [1] `ia-unidad-1.md` | the answer says the material has no information on learning without labels and cites the supervised-learning chunk: the retrieval missed the passage because the follow-up question ("Y el que no usa etiquetas…") is retrieved without the conversation | retrieval ignores the conversation (known limit of the golden set and the design) and a stale marker from the history numbering |
| `follow-02` | [1] `ia-unidad-2.md` | same: honest "no information" answer over a chunk without the accepted passage | same, stale marker |

So four of the six are an impure source list (the passage is among the cited chunks, with an extra chunk), and two are retrieval misses on follow-ups where the model refused in words and still cited a marker. Stale markers (a marker the history or a chunk already contained) appear in `follow-01`, `follow-02` and `follow-04`. These are the behaviours TD-062 lists ("the model may cite a marker its text does not rely on", the numbering that restarts at `[1]` in each turn, retrieval that ignores the conversation); this run adds a first real-model measurement at golden-set scale: 28 of 32 answers carried a valid marker and 4 fell back, and TD-062 is neither closed nor changed by it.

## Observations and limits

- The baseline's critical count of 6 includes four impure source lists whose number depends on how many chunks the model chooses to cite, so it can move between two identical runs. The repeated baseline will show how much; if it moves, the rule "no tolerance for critical indicators" will give `inconclusive` for options that fall between the two baselines. A split of the metric (no accepted passage cited: 2 cases; extra source beside an accepted one: 4 cases) would be a change of the approved criterion E2 and is **not** done here: it is a question for the owner.
- One run says nothing about variability and nothing about the preferences. Nothing here is evidence about the capability, and it is not a production validation.
- The quota left on the provider side was not read by the agent (the owner confirmed it).

## Evidence

`reports/stage-b/2026-12-05-rag-evaluation-answers-01690d1.json` and `.md` (every answer kept), `reports/stage-b/2026-12-05-baseline-run.log` (key scrubbed). Nothing is committed; the other five runs are not authorised and were not started.
