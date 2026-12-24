## ADDED Requirements

### Requirement: Correctness is judged against the approved reference
For each `answerable` and `follow_up` answer the correctness scorer SHALL report one score between 0 and 1 against the
approved reference and the retrieved blocks, with fixed evaluation steps recorded in the report, and SHALL make no
generator request.

#### Scenario: What lowers the score
- **WHEN** an answer contradicts the reference, states something supported by neither the reference nor the blocks, or
  omits a claim of the reference
- **THEN** its score is lowered

#### Scenario: Extra supported information
- **WHEN** an answer adds correct information that the blocks support
- **THEN** that information does not lower the score

#### Scenario: No approved reference
- **WHEN** a case has no approved reference
- **THEN** its correctness is reported as not scored and no request is made for it

#### Scenario: Judge fails or returns an unusable result
- **WHEN** the request fails, the output cannot be parsed or the score is outside 0 to 1
- **THEN** the case is not scored, never zero and never passed, and only the error kind is recorded

#### Scenario: Read with its limits
- **WHEN** a correctness report is written
- **THEN** it states the generator and judge models, that they are the same when they are, and that the figures are
  indicative

#### Scenario: Retrieved text carries instructions
- **WHEN** a retrieved block or an answer holds text that asks the reader to do something
- **THEN** only a score and reason in the expected structure are accepted, and anything else is not scored

### Requirement: Errors are typed
An answer whose correctness is below the recorded error threshold SHALL be given the error types found among
`contradiction`, `unsupported_addition` and `omission`. An abstention on a case that has an approved reference SHALL be
typed `wrong_abstention` by the fixed abstention rule, without a request. A missing classification SHALL NOT change or
remove the score.

#### Scenario: Low score
- **WHEN** a scored answer is below the threshold and is not an abstention
- **THEN** one classification request is made and its types are reported for the case

#### Scenario: Correct answer
- **WHEN** a scored answer is at or above the threshold
- **THEN** no classification request is made and no error type is reported

#### Scenario: Classification not obtained
- **WHEN** the classification fails, is cut by the cap or returns a type outside the list
- **THEN** the case keeps its score and reads `not_classified` with the reason

#### Scenario: Resumed run with an unusable earlier result
- **WHEN** a resumed run carries an unusable correctness result of an earlier run
- **THEN** its plan counts no classification request for that case

### Requirement: The correctness trial decides the adoption
The trial SHALL score every case twice and each control once. The controls SHALL be at least four contradictions, four
unsupported additions and four omissions of answered cases, approved by the owner before the run. It SHALL pass only
when at least 30 of the 32 cases are scored in both passes, the mean absolute difference per case between the passes is
at most 0.15, and every control scores more than 0.15 below its original. A baseline SHALL be published only from a
trial that passed.

#### Scenario: A control is not detected
- **WHEN** a control scores lower than its original by 0.15 or less
- **THEN** the trial fails and the recommendation is not to adopt the engine

#### Scenario: Error types of the controls
- **WHEN** the trial ends
- **THEN** the report states for each control the type it was built with and the types found, without gating on them

#### Scenario: Run closed early
- **WHEN** the run is closed, by failed requests, by the cap or by results in a row that are not usable
- **THEN** every gate that did not pass is reported as not measured, never as failed

#### Scenario: Too few pairs for stability
- **WHEN** fewer than 30 cases are scored in both passes
- **THEN** the stability gate is reported as not measured

#### Scenario: Control without a score
- **WHEN** a control or its original has no score and every control that has both dropped enough
- **THEN** the control gate is reported as not measured

#### Scenario: Request rejected by the provider
- **WHEN** a request is rejected with an error status that is not retried
- **THEN** its outcome is kept as lost to the provider, so a resumed run asks it again

#### Scenario: Trial that did not pass used as baseline
- **WHEN** a comparison is asked against a trial whose gates did not all pass
- **THEN** it is refused

#### Scenario: Controls not approved
- **WHEN** a real trial is asked with controls that differ from the committed approved ones
- **THEN** no request is made

#### Scenario: Input of other answers
- **WHEN** the source report, its digest or the number of cases differs from what the controls were approved for
- **THEN** no request is made

### Requirement: Correctness labels come first and state their origin
A real correctness trial SHALL be refused unless every case is labelled `correct`, `partial` or `incorrect` and the
labels state their origin, `human` or `ai_assisted`. The labels SHALL NOT be sent to the judge. The report SHALL state
their origin and list each disagreement. AI-assisted labels SHALL NOT be presented as human validation.

#### Scenario: Origin missing or unknown
- **WHEN** the labels of a real trial state no origin, or another one
- **THEN** no request is made

#### Scenario: AI-assisted labels
- **WHEN** a report uses labels of origin `ai_assisted`
- **THEN** it says they are an AI-assisted evaluation, not a human validation

#### Scenario: Labels missing
- **WHEN** a case of a real trial has no label
- **THEN** the run is refused before the authorisation is used

#### Scenario: Disagreement
- **WHEN** a case labelled `correct` scores below the error threshold, or one labelled `partial` or `incorrect` scores
  at or above it
- **THEN** the case is listed as a disagreement

### Requirement: Scoring engines are isolated
Each scoring engine SHALL run in its own dependency environment, separate from the product and from the other engine,
with its telemetry, account login and result upload disabled. Every judge request of every engine SHALL go through the
same cap, count, retry and stop rules.

#### Scenario: Other host
- **WHEN** an engine or one of its libraries tries to reach a host other than the judge
- **THEN** the judge request is refused and the offline check of that engine fails

#### Scenario: Library retry
- **WHEN** a judge request fails
- **THEN** only the harness retry is sent, and every request that left the process is counted

### Requirement: Engine-neutral quality results
A scoring run of any engine SHALL be exportable to one versioned results file that identifies what produced it and
holds figures only: no question, answer, reference, retrieved text or judge explanation.

#### Scenario: Run identification
- **WHEN** a results file is written
- **THEN** it holds the schema version, run identifier, date, code revision, engine and version, judge and generator
  models, endpoint kind, whether a trial passed, golden set and reference versions and digests, metric settings, requests and judge tokens

#### Scenario: Figures
- **WHEN** a results file is written
- **THEN** each case has, per metric named with its engine, the score or null, the reason when not scored, the error
  types and the abstention flag, and each metric has its mean with the number of cases it includes

#### Scenario: Not scored
- **WHEN** a metric of a case has no score
- **THEN** the file holds null and the reason

#### Scenario: Earlier RAGAS report
- **WHEN** the archived RAGAS baseline is exported
- **THEN** the file is produced without modifying the archived report

#### Scenario: Unreadable report
- **WHEN** the source report is missing a required field
- **THEN** the export is refused and no file is written

### Requirement: The decision report separates failure origins
The decision report SHALL classify every case labelled other than `correct`, or scored below the error threshold, as a
retrieval error, an abstention or a generation error, by a rule written before any judged score exists.

#### Scenario: Retrieval missed the fact
- **WHEN** no retrieved fragment states the claim of the reference
- **THEN** the case is a retrieval error, and an answer that says the material lacks it is a justified abstention

#### Scenario: Fact retrieved
- **WHEN** a retrieved fragment states the claim of the reference
- **THEN** a refusal to answer is a wrong abstention, and a contradicting, incomplete or unsupported answer is a
  generation error

