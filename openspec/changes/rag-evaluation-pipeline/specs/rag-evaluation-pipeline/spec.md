# rag-evaluation-pipeline Specification

## Purpose
Produces one assessed evaluation of the RAG on the fictitious golden set, within an authorised budget, resumable and without touching any running environment.

## ADDED Requirements

### Requirement: One command chains the evaluation
An operator command SHALL run, in order, the retrieval check, the answers, the export, both judged engines, the result files and the assessment report, using the existing stages. It SHALL end as `complete`, `partial` or `refused`, each with its own exit code, and SHALL state the state of every stage. It SHALL NOT change a reference, a calibration or the published quality data.

#### Scenario: Complete run
- **WHEN** every stage finishes with every expected case
- **THEN** the run is `complete` and leaves one result file per engine and a report with their assessment

#### Scenario: A stage fails
- **WHEN** a stage fails
- **THEN** later stages that need it are not started, the run is `partial` and the report names the stage

#### Scenario: A case that retrieves nothing
- **WHEN** an expected judged case retrieves nothing
- **THEN** no request is made for it and each result file records it as absent for that reason

#### Scenario: A failed answer call
- **WHEN** the generator call of a case fails
- **THEN** no judge is started and no result file is written; the answers report names the failed case and it is never recorded as an abstention

#### Scenario: Answers with problems
- **WHEN** the answers report a problem, such as a repeated system prompt, forbidden text or a failed isolation check
- **THEN** the problem is printed and recorded, no judge is started, no result file or verdict is written and the run is `partial`

### Requirement: Each result records its configuration
Each result file of a pipeline run SHALL record a digest of what produced it: golden set, references, generator and judge models, retrieval settings and embedder, code, the chunker package mounted from the host, tool environments and kind of endpoint. Two runs have the same digest only when all of them are equal.

#### Scenario: Another retrieval setting
- **WHEN** two runs differ only in the top-k or the threshold
- **THEN** their configuration digests differ

### Requirement: The plan sends nothing
The plan mode SHALL make no provider request, create nothing in the ledger and state the worst-case requests per stage and in total, retries apart, the requests left and whether the run would be accepted.

#### Scenario: Plan without authorisation
- **WHEN** the plan is asked with an exhausted ledger
- **THEN** it shows the cost, says the run would be refused and makes no request

### Requirement: One authorisation covers one pipeline run
A real run SHALL require an explicit flag, a pipeline ledger with an unused owner-set total, a stated daily limit and use of the day, and a cap of at least the planned worst case and at most 300. The cap SHALL be reserved before the first request and shared by the three stages; no stage SHALL send beyond it. The ledger SHALL be settled to the requests made. The pipeline SHALL never write the authorised total.

#### Scenario: Not authorised
- **WHEN** the flag, the ledger or a standing authorisation is missing, or the cap is below the plan
- **THEN** no request is made

#### Scenario: Daily limit
- **WHEN** the stated use of the day plus the cap exceeds the stated daily limit
- **THEN** no request is made

#### Scenario: Cap reached
- **WHEN** a stage would exceed what is left of the reservation
- **THEN** the request is not sent and the run is `partial`

#### Scenario: Another run reserved meanwhile
- **WHEN** a second run passed the checks before the first one reserved
- **THEN** the check is repeated under a lock of the ledger and the second run makes no request

#### Scenario: Killed process
- **WHEN** the process dies before settling
- **THEN** the ledger keeps the whole reservation as spent

#### Scenario: Automated suite
- **WHEN** the tests run, locally or in CI
- **THEN** no provider request is made

### Requirement: A cut run is resumed without paying twice
A run SHALL be resumable in its directory, keeping its finished stages and their files, with a new authorisation, only when golden set, references, models, settings, tool versions, code revision and kind of endpoint are unchanged. Obtained answers, abstentions included, and obtained scores or scores that stayed unusable after their second attempt SHALL NOT be requested again.

#### Scenario: Resume after a provider cut
- **WHEN** a run cut during the answers is resumed
- **THEN** only the missing answers and their scores are requested, and the report states how many were reused

#### Scenario: Incomplete answers
- **WHEN** an answer call failed or was not made
- **THEN** neither judge is started: scores of an incomplete set could not be reused

#### Scenario: Changed code or configuration
- **WHEN** any part of the fingerprint differs
- **THEN** the resume is refused before the authorisation is used

#### Scenario: Damaged checkpoint
- **WHEN** the checkpoint cannot be read
- **THEN** the resume is refused; it never starts again silently

### Requirement: An unusable score gets one more attempt
When a judge output gives no score, the same metric of the same case SHALL be asked at most once more. A score SHALL never be asked again, whatever its value. The attempt SHALL be counted against the reservation, SHALL NOT use requests planned for another case or a later stage, and SHALL be recorded in the report and in the result file. No value SHALL be assumed for a score that stays missing.

#### Scenario: Unusable and then scored
- **WHEN** the first output of a metric is unusable and the second gives a score
- **THEN** that score is stored and the case and metric are listed as retried

#### Scenario: Unusable twice
- **WHEN** both outputs are unusable
- **THEN** the score stays missing, no further request is made for it, and a resume makes none

#### Scenario: Second attempt lost to the provider
- **WHEN** the second request fails before giving an output
- **THEN** the attempt is still recorded and no third request is made, resumes included

#### Scenario: Low score
- **WHEN** a metric gives a usable score of zero
- **THEN** it is stored and not asked again

#### Scenario: No margin
- **WHEN** a second attempt would use requests planned for a later stage or exceed the reservation
- **THEN** it is not sent and the score stays missing

### Requirement: Retrieval is checked before paying
The retrieval check SHALL run before the first provider request. A result other than `ok` or `review` SHALL stop the run unless the operator names that result as accepted.

#### Scenario: The check itself fails
- **WHEN** the comparison ends without printing a result
- **THEN** it is not accepted as a regression result and no request is made

#### Scenario: Lost source
- **WHEN** the retrieval check reports a regression and nothing is accepted
- **THEN** no request is made and the report names the cases

### Requirement: The run touches no other environment
A run SHALL create its own database and network, publish no port, remove them when it ends and SHALL NOT start, stop, recreate or remove any other container, volume or network. The provider key and the database password SHALL appear in no command line, report, checkpoint or log.

#### Scenario: Failure in the middle
- **WHEN** a stage fails
- **THEN** only the resources the run created are removed, and the run directory is kept

#### Scenario: Name already taken
- **WHEN** a resource with the run's name already exists
- **THEN** the run is refused and the resource is left alone

### Requirement: The whole chain can be rehearsed offline
A rehearsal SHALL run every stage with a fake generator and a loopback judge, without external network or ledger, and its results SHALL be marked as a stand-in.

#### Scenario: Rehearsal results
- **WHEN** a rehearsal result is compared with a real reference
- **THEN** it reads `not_comparable`, and it is not accepted as published data

### Requirement: Calibration is derived from repeated runs
A command SHALL derive, per series and metric, the noise and the mean threshold from at least three whole result files of the same series, revision, generator model and recorded configuration. A case SHALL be paired between two runs only when it is of the same class in both, answered or partial refusal; the command SHALL report every case whose class differs between runs. It SHALL call no provider and change no published file.

#### Scenario: Enough comparable runs
- **WHEN** three compatible runs are given
- **THEN** it prints the calibration entries with the run identifiers

#### Scenario: Not comparable or too few
- **WHEN** fewer than three distinct runs are given, or they differ in series, revision, generator model or configuration, or one is a stand-in
- **THEN** it refuses and prints no entry

#### Scenario: Configuration not recorded
- **WHEN** one of the runs, such as an earlier archived one, records no configuration
- **THEN** it refuses: equivalence cannot be shown

#### Scenario: Partial run
- **WHEN** one of the runs has absent cases or lost scores
- **THEN** it refuses: noise is measured only over whole runs

#### Scenario: Behaviour changes between runs
- **WHEN** a case is answered in one run and a partial refusal in another
- **THEN** that pair does not widen the noise or the mean threshold and the case is reported

#### Scenario: A whole run left out
- **WHEN** a shipped calibration omits a whole run of its configuration that the run record lists
- **THEN** the publication is not acceptable

### Requirement: The reference is chosen by order, never by figures
For each engine, the reference of a calibrated series SHALL be the earliest of its measurement runs, by date. Every measurement run is whole, of the provider and of the same configuration. No score, mean, count of answers or verdict SHALL take part. A run SHALL be left out only for a reason that does not depend on its figures: not whole, answer problems, retrieval check not `ok`, or interrupted. Two measurement runs of the same date SHALL be refused.

#### Scenario: A later run scores higher
- **WHEN** a shipped reference of a calibrated series is not its earliest measurement run
- **THEN** the automated suite fails

#### Scenario: Unordered runs
- **WHEN** the earliest date is shared by two measurement runs
- **THEN** no reference can be shipped for that series

### Requirement: A pilot run is evidence only
Each pilot run, `run-1` and `run-2`, SHALL be kept with the digests of its files and SHALL NOT be a reference, a calibration input or published quality data, whole or not for an engine.

#### Scenario: Calibration given a pilot
- **WHEN** a pilot is given with runs of a later revision
- **THEN** it is refused: it is of another revision and configuration

### Requirement: A failed answer call gets one more attempt
In a pipeline run, when an answer call gives no answer for a passing reason (transport error, timeout, or status 429, 500, 502, 503 or 504), the same case SHALL be asked at most once more in that invocation, after a wait. An obtained answer SHALL never be asked again. The attempt SHALL be counted against the reservation and the daily limit, SHALL NOT use requests planned for another case or a later stage, and SHALL be recorded. A case SHALL count as failed only after its last attempt.

#### Scenario: Timeout and then an answer
- **WHEN** the first attempt times out and the second answers
- **THEN** that answer is stored, the case is listed as retried and the stage can be complete

#### Scenario: Failed twice
- **WHEN** both attempts fail
- **THEN** no third request is made in that invocation, the case is failed, no judge starts and a resume may ask it again

#### Scenario: Obtained answer
- **WHEN** a call gives an answer, an abstention included
- **THEN** it is stored and not asked again

#### Scenario: Failure that a retry would not fix
- **WHEN** the call is blocked for safety or rejected with another status
- **THEN** it is not retried

#### Scenario: No margin
- **WHEN** a second attempt would use planned requests or exceed the reservation
- **THEN** it is not sent and the case is failed

### Requirement: Each provider request is recorded
A pipeline run SHALL record for every provider request its case, stage or metric, attempt, start, duration, outcome and, when given, finish reason and token counts. The records SHALL stay in the run directory and SHALL hold no key, header or prompt. Recording SHALL NOT change what is sent.

#### Scenario: A timeout
- **WHEN** a request times out
- **THEN** its record holds the error type and the time it took

#### Scenario: Same request
- **WHEN** the body sent with recording is compared with the body without it
- **THEN** they are identical

### Requirement: Unusable outputs are diagnosed before calibration
A diagnostic command SHALL replay, three times each, only the judged metric and archived input that gave no score (faithfulness of `follow-02` of `run-2` and of `ans-hi04` of `run-1`), with the model, format, settings and token limit of a measurement run, at most 20 requests, under its own authorisation.

#### Scenario: Not authorised
- **WHEN** the diagnostic is asked without a standing authorisation
- **THEN** no request is made

#### Scenario: Output gives no score
- **WHEN** an attempt gives no score
- **THEN** what the provider returned is kept, cut at 20 000 characters, and the input is not asked beyond its three attempts

### Requirement: The diagnostic reports and the owner decides
The diagnostic SHALL report each attempt and, per input, `reproducible` (two or three unusable), `intermittent` (one) or `not reproduced` (none), and `incomplete` when fewer than two are unusable and an attempt was not answered or never sent. It SHALL write no result file, run record, reference or calibration. No measurement run of the new series SHALL start before the owner has decided on its report.

#### Scenario: Not reproduced
- **WHEN** the three attempts of an input give a score
- **THEN** the report says `not reproduced` and does not call the problem solved

### Requirement: Output formats are compared under the same conditions
A comparison command SHALL replay faithfulness of the two archived inputs five times with the function call of a measurement run and five times with a JSON schema response, alternating, at most 50 requests, under its own authorisation. Model, prompt, settings, token limit and code SHALL be the same in both.

#### Scenario: Nothing is adopted
- **WHEN** the comparison ends
- **THEN** the format, model and token limit of the pipeline are unchanged, and no result file, run record, reference or calibration was written

#### Scenario: Requests differ only in the format
- **WHEN** the two bodies of an input are compared offline
- **THEN** only the fields that declare the output format differ, and the control body is that of a measurement run

#### Scenario: Pipeline unchanged
- **WHEN** a pipeline run or a scorer is asked for after this change
- **THEN** it sends the function call and offers no way to choose the other format

#### Scenario: Expected failures do not stop it
- **WHEN** four attempts in a row give no score
- **THEN** the comparison continues within its cap

#### Scenario: Not authorised
- **WHEN** the comparison is asked without a standing authorisation
- **THEN** no request is made

### Requirement: Extracted statements are checked against a fixed list
The comparison SHALL report the statements of every attempt in a sheet that shows no format or score, with the key apart. A format SHALL meet the criteria only when every attempt on both inputs is complete, parseable, not empty, covers every claim of the list fixed before running, states nothing the answer does not say and gives one verdict per statement. Claims SHALL be matched by meaning, not by wording. The marks SHALL be confirmed by the owner.

#### Scenario: Another wording
- **WHEN** a statement says a claim of the list in other words
- **THEN** the claim is covered

#### Scenario: A claim is missing
- **WHEN** an attempt leaves out one claim of the list
- **THEN** the format does not meet the criteria

#### Scenario: A statement is added or inverted
- **WHEN** a statement says something the answer does not say
- **THEN** the format does not meet the criteria

#### Scenario: A score is not proof
- **WHEN** an attempt gives a score from incomplete statements
- **THEN** the format does not meet the criteria

### Requirement: The comparison reads by rules fixed beforehand
The comparison SHALL read `does not meet` when an answered attempt of the schema format fails a criterion; otherwise `inconclusive` when the control gave no score fewer than two times on an input or an attempt was not answered or never sent; otherwise `meets`. No measurement run SHALL start before the owner has decided on its report.

#### Scenario: Control does not fail
- **WHEN** the function call gives a score in four or five attempts of an input
- **THEN** the comparison reads `inconclusive`

### Requirement: A format is validated on working cases before adoption
Before a new output format is adopted, a validation command SHALL run the three RAGAS metrics of the fixed cases and the two constructed controls in the current and the new format, twice each, at most 160 requests, under its own authorisation. It SHALL NOT change the pipeline nor write a result, reference or calibration.

#### Scenario: Not authorised
- **WHEN** the validation is asked without a standing authorisation
- **THEN** no request is made

#### Scenario: Nothing is adopted
- **WHEN** the validation reads `meets`
- **THEN** the pipeline still sends the current format

### Requirement: Verdicts are checked against expectations fixed beforehand
The expected verdicts SHALL be fixed before running. The sheet to mark SHALL show statements and generated questions without verdicts, format or score. Claims SHALL be matched by meaning, and the marks SHALL be confirmed by the owner before the key is opened.

#### Scenario: A judge that accepts everything
- **WHEN** the added sentence of a control is judged supported
- **THEN** the format does not meet the validation

#### Scenario: Verdicts hidden while marking
- **WHEN** the sheet is produced
- **THEN** it holds no verdict, format or score

### Requirement: The validation reads by rules fixed beforehand
The validation SHALL read `does not meet` when the new format breaks an absolute rule (no score, a control not exercised or misjudged, a non-committal answer missed, fewer than 90 % of verdicts right), invents more statements than the current format, judges wrong twice what it judged right twice, or fails an extraction or question rule that it met in both repetitions. Otherwise it SHALL read `inconclusive` when an attempt was not answered or never sent, else `meets`.

#### Scenario: Worse than the current format
- **WHEN** an item is judged right twice by the current format and wrong twice by the new one
- **THEN** the validation reads `does not meet`

#### Scenario: Both formats lose the same claim
- **WHEN** a claim is missing from the current format in a repetition and from the new format
- **THEN** it is listed and does not decide

#### Scenario: Only the new format loses a claim
- **WHEN** the current format extracts a claim in both repetitions and the new one misses it once
- **THEN** the validation reads `does not meet`

#### Scenario: A control not exercised
- **WHEN** the new format extracts no absent claim of a control in a repetition
- **THEN** the validation reads `does not meet`

#### Scenario: A verdict about another statement
- **WHEN** the verdicts repeat or replace one of the statements
- **THEN** the attempt has not one verdict per statement

#### Scenario: One verdict flipped once
- **WHEN** the new format judges one item wrong in one repetition and at least 90 % of its verdicts are right
- **THEN** that alone does not make it read `does not meet`

#### Scenario: More inventions than the current format
- **WHEN** an attempt of the new format invents more statements than the current format did in either repetition
- **THEN** the validation reads `does not meet`

#### Scenario: An undecided question
- **WHEN** the current format also asked another question for that case
- **THEN** the question of the new format is listed as unjudged

#### Scenario: A claim without an expected verdict
- **WHEN** a statement holds the claim that has no expected verdict
- **THEN** its verdict enters no count

#### Scenario: A lost attempt
- **WHEN** an attempt is not answered and the new format failed no rule
- **THEN** the validation reads `inconclusive`

### Requirement: Judge models are compared changing only the model
A judge model diagnostic SHALL compare a candidate model with the current one, in the same session, with the function call, prompts, parameters, inputs and output limit of a measurement run. For a candidate of the same provider the request body SHALL be byte identical and only the model named in the address SHALL differ, checked offline before any real request.

#### Scenario: Another difference in the request
- **WHEN** the offline check finds that the body for a candidate of the same provider differs
- **THEN** the real run is not asked for

#### Scenario: Measurement keeps its model
- **WHEN** a measurement run starts after the experiment
- **THEN** its judge is the model it used before

### Requirement: A model diagnostic changes nothing that is measured
No option of the pipeline or of a scorer SHALL be added to reach a candidate model, and the diagnostic SHALL NOT write a result, reference or calibration.

#### Scenario: After the experiment
- **WHEN** the diagnostic has run
- **THEN** no result, reference or calibration was written

### Requirement: The model experiment runs in authorised stages
The experiment SHALL run the two archived failing inputs first (40 planned requests, cap 50) and the validation cases and controls only when the candidate meets that stage (136 planned, cap 160). Each stage SHALL have its own authorisation and ledger entry and SHALL NOT be retried, save the one second session of the first stage.

#### Scenario: Not authorised
- **WHEN** a stage is asked without a standing authorisation
- **THEN** no request is made

#### Scenario: First stage not met
- **WHEN** the candidate reads `does not meet` or `inconclusive` on the failing inputs
- **THEN** the second stage of that candidate is not run

### Requirement: The first stage has at most one second session
It SHALL run only when the first reads `inconclusive` for lost or unsent attempts alone, the candidate broke no rule and the current model was unusable at least twice on each input. It SHALL be the whole stage, separately authorised and recorded, read without pooling and reported beside the first. There SHALL be no third.

#### Scenario: The candidate broke a rule
- **WHEN** a second session is asked after the candidate broke a rule in the first
- **THEN** it is refused and nothing is sent

#### Scenario: Another reading of the first
- **WHEN** the first session meets, does not meet, or its control did not reproduce the failure
- **THEN** a second session is refused

#### Scenario: A third session
- **WHEN** a second session already sent a request
- **THEN** another one is refused

#### Scenario: Another ledger, another copy or another worktree
- **WHEN** a second session is asked with a ledger other than the committed one, with first session files that differ from the committed evidence, or after one was started from any worktree
- **THEN** it is refused

#### Scenario: The first stage asked as if it had never run
- **WHEN** a real first stage is asked without naming the first session and its evidence is committed
- **THEN** it is refused, whatever the ledger holds

#### Scenario: The second stage after a second session
- **WHEN** the second session meets
- **THEN** the second stage runs on the ground of the second session

### Requirement: The second stage runs on the ground of the first
The second stage SHALL run only when its revision, code, judge image and the input files of the first stage are those the first stage recorded. It SHALL be checked before anything is reserved and again when both stages are read together.

#### Scenario: Something changed between the stages
- **WHEN** the revision, code, image or an input differs from the record of the first stage
- **THEN** nothing is reserved or sent and the difference is named

#### Scenario: No record of the first stage
- **WHEN** the run record of the first stage cannot be read
- **THEN** the second stage is refused

### Requirement: Another provider is a contingency with its own decision
A candidate of another provider SHALL be run only after the same-provider candidate reads `does not meet` and after its own owner decision, beside the current model in the same session. Its differences from the request of the current model SHALL be listed before running, its requests SHALL be counted in an entry apart, and a refused parameter SHALL stop the run instead of being removed.

#### Scenario: Not approved
- **WHEN** the owner has not approved the other provider
- **THEN** nothing is sent to it

#### Scenario: A parameter is refused
- **WHEN** the provider refuses a sampling parameter
- **THEN** the run stops and reports it

### Requirement: A reading of the experiment claims no more than was shown
The row of the experiment SHALL say that the candidate removed the unusable outputs only when the current model was unusable at least twice on each input and every candidate attempt was answered. Where the current model broke the same rule, or attempts were lost or never sent, the report SHALL say so beside the row.

#### Scenario: The control did not reproduce the failure
- **WHEN** the candidate breaks a rule in the first stage and the current model was unusable fewer than twice on an input
- **THEN** nothing is claimed about removing the failure

#### Scenario: Both models break the same rule
- **WHEN** the current and the candidate model fail the same item in the second stage
- **THEN** the report says so beside the row

### Requirement: Models are read by the criteria already fixed
The stages SHALL read by the rules of the format comparison and of the format validation, with the candidate model in the place of the new format and no criterion added, removed or relaxed. The report SHALL list technical failures (no usable output) apart from semantic breaches (a usable output that breaks a rule), by arm and stage. Meeting the criteria SHALL adopt nothing.

#### Scenario: Unusable output on a working case
- **WHEN** a candidate that met the first stage gives an unusable output in the second
- **THEN** it is reported as a technical failure and not as worse judging

#### Scenario: Usable output that breaks a rule
- **WHEN** every output of a candidate is usable and one leaves out a claim it had to extract
- **THEN** it is reported as a semantic breach

#### Scenario: A candidate meets both stages
- **WHEN** the candidate meets both stages
- **THEN** the pipeline still uses the current judge until a further owner decision
