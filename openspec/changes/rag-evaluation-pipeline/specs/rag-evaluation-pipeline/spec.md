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
A run SHALL be resumable in its directory, keeping its finished stages and their files, with a new authorisation, only when golden set, references, models, settings, tool versions, code revision and kind of endpoint are unchanged. Obtained answers, abstentions included, and obtained or unusable scores SHALL NOT be requested again.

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
A command SHALL derive, per series and metric, the noise and the mean threshold from at least three result files of the same series, revision, generator model and recorded configuration, and SHALL report the cases that changed between answered and abstained. It SHALL call no provider and change no published file.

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
