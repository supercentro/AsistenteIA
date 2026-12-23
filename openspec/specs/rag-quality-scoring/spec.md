# rag-quality-scoring Specification

## Purpose
Measures the faithfulness, relevancy and reference answer coverage of stored answers of the chat pipeline with a model as judge, within an authorised request budget, and compares runs with a published baseline.

## Requirements

### Requirement: Stored answers are scored without generating them again
Scoring SHALL take the question, earlier messages and answer from an archived answers report, and the context from the blocks rebuilt offline by the production read path. It SHALL make no generator request.

#### Scenario: Rebuilt context matches the stored answer
- **WHEN** the rebuilt blocks reproduce the stored citation classification of an answer
- **THEN** that answer is scored with those blocks

#### Scenario: Context cannot be reproduced
- **WHEN** they do not reproduce it, or the golden set digest differs from the report
- **THEN** the case is reported as not scored with the reason and no judge request is made for it

#### Scenario: Retrieval fails or returns nothing
- **WHEN** the rebuild fails, or a stored answer has no retrieved block
- **THEN** the run reports it and does not score that answer

### Requirement: Reference answers are validated by the owner
Reference answer coverage SHALL use only reference answers that the owner has approved. References SHALL be versioned outside the golden set directory, so that the digest of the golden set does not change.

#### Scenario: Reference not approved
- **WHEN** a case has no approved reference
- **THEN** its coverage is reported as not scored, and its other metrics are still computed

#### Scenario: Material covers a question only partly
- **WHEN** the owner marks a case as partly covered by the material, with a reason
- **THEN** its reference claims only what the material says, its scores are computed and averaged like any other, and every report that holds the case names it with that reason

#### Scenario: Follow-up relevancy
- **WHEN** the answer relevancy of a follow-up is scored
- **THEN** the question compared is its standalone version approved by the owner, and without one that metric is not scored and no request is made for it

#### Scenario: Input that is not the approved fictitious set
- **WHEN** a real run is asked for an input whose golden set, references or standalone questions differ from the committed approved ones
- **THEN** no request is made

### Requirement: Three judged metrics, never defaulted
For each `answerable` and `follow_up` answer the scorer SHALL report faithfulness to the retrieved blocks, answer relevancy and reference answer coverage. A metric that cannot be obtained SHALL be reported as not scored, never as zero or as passed, and averages SHALL state how many cases they include.

#### Scenario: Judge fails or returns an unusable result
- **WHEN** a judge request fails or its output cannot be parsed
- **THEN** that metric of that case is not scored and only the error kind is recorded

#### Scenario: Judge returns an empty or inconsistent output
- **WHEN** the judge returns no statements, claims or question, a verdict other than 0 or 1, or a number of verdicts different from the statements it judged
- **THEN** the metric is not scored, even if the library would return a number

#### Scenario: Nothing usable comes back
- **WHEN** four metrics in a row end without a usable result, not counting those lost to a transient failure or cut by the cap
- **THEN** no further request is made

#### Scenario: Deterministic citation metrics stay
- **WHEN** a scoring report is written
- **THEN** it also carries the citation figures of the source report, unchanged by the judge

#### Scenario: Source footer
- **WHEN** a stored answer ends with a footer that only lists source files and pages
- **THEN** the judge receives the answer without that footer, the report says so, and the archived answer and its citation figures are unchanged

#### Scenario: Citation markers
- **WHEN** the answer relevancy or the reference coverage of an answer with citation markers is scored
- **THEN** the judge receives the answer without the markers that point to a retrieved block, faithfulness still receives them, the report says so, and the archived answer and its citation figures are unchanged

### Requirement: Coverage of the reference answer is not correctness
Reference answer coverage (in Spanish «Cobertura de la respuesta de referencia») SHALL be the share of the claims of the approved reference that the answer states. Claims of the answer that the reference does not make SHALL NOT lower it. No report SHALL call it accuracy or correctness.

#### Scenario: Extra information
- **WHEN** an answer states every claim of the reference and more
- **THEN** its coverage is 1

#### Scenario: Partial coverage
- **WHEN** an answer states only some of the claims of the reference
- **THEN** its coverage is that share

#### Scenario: Read with its limit
- **WHEN** a report is written
- **THEN** it names the metric as reference answer coverage and says that it does not detect added or wrong statements

### Requirement: Abstentions are reported apart
An answer that opens by saying that the material or context does not contain what was asked SHALL be identified by a fixed rule, listed in the report with its scores, and left out of the averages of the answered cases.

#### Scenario: Abstention
- **WHEN** such an answer is scored
- **THEN** it counts in the abstention figures and not in the main averages

#### Scenario: Partial answer
- **WHEN** an answer gives content and only later says that something else is missing
- **THEN** it counts as answered

### Requirement: The trial detects unfaithful answers by a margin
The trial of a scoring library SHALL pass its discrimination gate only when every deliberately unfaithful control scores more than 0.15 below the faithfulness of the original answer. Its cases SHALL be answered ones, not abstentions.

#### Scenario: Small drop
- **WHEN** a control scores lower than the original by 0.15 or less
- **THEN** the gate fails

### Requirement: Judge requests are explicit and bounded
A real judge run SHALL require an explicit flag and a ledger with an owner-set total, SHALL announce the requests it plans, SHALL count every request that leaves the process, retries included, SHALL stop at the cap, SHALL retry a transient failure at most once after a wait, SHALL stop after three failed calls in a row and SHALL never run in the automated suite or CI. One authorisation SHALL cover one run.

#### Scenario: Not requested or not authorised
- **WHEN** the flag or the ledger is missing, or the authorisation was already used
- **THEN** no request is made and no run directory is left

#### Scenario: Cap reached
- **WHEN** the next request would exceed the cap
- **THEN** it is not sent, the remaining metrics are reported as not scored and the report says why

#### Scenario: Transient failure
- **WHEN** a request fails with a timeout, a connection error or status 429, 500, 502, 503 or 504
- **THEN** the same request is sent once more after a wait, the retry counts against the cap, and both attempts are kept in the trace

#### Scenario: Failure that a retry would not fix
- **WHEN** a request is rejected with any other error status, or the cap has no room for a retry
- **THEN** it is not retried

#### Scenario: Calls keep failing
- **WHEN** three calls in a row fail, each after its retry if it had one
- **THEN** no further request is made

#### Scenario: A request hangs
- **WHEN** the judge does not answer within 60 seconds
- **THEN** the request fails and counts as a failure

#### Scenario: A run that cannot give its result
- **WHEN** a case of the spike has no approved reference, no case of a full run has one, the planned requests exceed the cap or the cap exceeds the ceiling of the mode, or the output cannot be written
- **THEN** the run is refused before the authorisation is used

#### Scenario: A trial stopped by the provider or the cap
- **WHEN** the run is closed by failed requests or by the cap
- **THEN** every quality gate that did not pass is reported as not measured, never as failed

#### Scenario: Scores lost to the provider in a finished trial
- **WHEN** a trial ends without being closed, and a gate did not pass only because scores are missing after transient provider failures
- **THEN** that gate is reported as not measured only if the best values the lost scores could have taken would let it pass; a gate that the obtained scores already fail stays failed

#### Scenario: A request is rejected
- **WHEN** a judge request fails or ends without a usable output
- **THEN** its status, finish reason and a short error text without secrets are kept in the trace

#### Scenario: A run is interrupted
- **WHEN** the process dies during a run
- **THEN** the trace of the metrics already scored is on disk, each with its pass, score and outcome, and it is never left half written

#### Scenario: Secrets
- **WHEN** any run succeeds or fails
- **THEN** output, logs and reports contain no API key or database credential

### Requirement: An interrupted run can be resumed
A run SHALL be able to reuse the outcomes of an earlier run directory and request only what was lost to a transient provider failure or never completed. It SHALL do so only when the scoring input, spike plan, judge model, tool and version, metric settings, code revision and the kind of endpoint (provider or stand-in) are those of the earlier run. A resumed run needs its own authorisation.

#### Scenario: Resume
- **WHEN** a run resumes a compatible earlier one
- **THEN** no request is made for a score already obtained, the report states how many scores were reused, and its trace holds them so that it can be resumed again

#### Scenario: Unusable result
- **WHEN** the earlier run got a result for a metric that was not usable and was not lost to the provider
- **THEN** that metric is not requested again, stays not scored and counts as unusable in the gates, and the report states how many were carried over

#### Scenario: Stand-in run
- **WHEN** a run against the provider resumes a run made against a stand-in, or the reverse
- **THEN** the run is refused before the authorisation is used

#### Scenario: Real run without a code revision
- **WHEN** a run against the provider does not state its code revision
- **THEN** it is refused before the authorisation is used

#### Scenario: Incompatible or missing record
- **WHEN** the earlier directory has no readable record of what produced it, or any of those differs
- **THEN** the run is refused before the authorisation is used

### Requirement: No data leaves except to the judge
Only the fictitious golden set, its answers and references SHALL be sent, and only to the configured judge provider. Telemetry of the scoring libraries SHALL be disabled.

#### Scenario: Telemetry
- **WHEN** a scoring run executes
- **THEN** no request to an analytics or vendor platform host is made

### Requirement: Reports identify what produced them
A scoring report SHALL state the source report, golden set version and digest, reference version, judge model, scoring tool and version, metric settings, date, code revision, requests made, judge tokens and the per-case scores, in Markdown and JSON.

#### Scenario: Real or simulated
- **WHEN** a report is written
- **THEN** it states whether the judge was the provider or a stand-in

#### Scenario: Generator and judge are distinct
- **WHEN** a report is read
- **THEN** the generator model of the answers and the judge model are stated separately, and the report says that judged figures are indicative

### Requirement: Judged figures are contrasted with human labels
The baseline SHALL include a table that contrasts the faithfulness scores with the owner's labels of the source-attribution review for the answers both cover, with the limits of those labels.

#### Scenario: Disagreement
- **WHEN** the judge scores as faithful an answer that has a pair the owner labelled as not supporting, or the reverse
- **THEN** the case is listed as a disagreement

### Requirement: Comparison with a baseline
A comparison SHALL report, per metric and case, the difference between a report and the baseline. It SHALL mark any drop of a deterministic metric as a regression and a judged difference larger than the measured repeat noise as needing review. It SHALL NOT block any pipeline.

#### Scenario: Not comparable
- **WHEN** the two reports differ in golden set digest, reference version, judge model, tool version, metric settings or kind of endpoint (provider or stand-in)
- **THEN** the judged figures are not compared and the command says which field differs
