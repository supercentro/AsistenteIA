# preference-answer-evaluation Specification

## Purpose
Define how the effect of the stored explanation preferences on the answers of a real model is measured, judged and reported, so that the owner can decide whether the capability may be used outside development.

## ADDED Requirements

### Requirement: The comparison is manual, bounded and on fictitious data
The evaluation SHALL run only by an explicit manual command with the real-model flags of the existing harness, a request cap and the owner-edited ledger, over the fictitious golden set and synthetic students in a disposable database. It SHALL never run in CI, against a persistent database or with real data.

#### Scenario: No authorisation, no call
- **WHEN** the real-model run is started without the allow flag, without a cap or with a ledger that cannot cover the planned requests
- **THEN** the harness refuses before any request and says which condition failed

#### Scenario: Staged execution
- **WHEN** the evaluation is prepared
- **THEN** every offline control (tests, the dry run with the real local embedder and the fake model, the comparison on fake reports) passes before any real call is requested, and each real run needs its own new authorisation of the owner

#### Scenario: Budget and ledger of this evaluation only
- **WHEN** real runs are planned
- **THEN** there are at most six runs (one baseline, one repeated baseline and four single-option runs), at most 270 estimated requests in total, counted in a ledger that belongs to this evaluation and is not the ledger of another change; having a plan does not authorise a request

#### Scenario: Continuous integration never calls the real model
- **WHEN** the CI pipeline runs
- **THEN** no job reads the key or contacts the provider, and the real-model tests stay deselected

### Requirement: Each preference is compared with the same run without preferences
For each of the four closed options the evaluation SHALL run the golden set with that option stored for every synthetic student and compare it with a run of the same revision with nothing stored, with the same questions, the same retrieved context and the same model settings.

#### Scenario: The baseline and the preference runs are comparable
- **WHEN** a comparison report is produced
- **THEN** it states the revision, the golden-set version, the model, the options stored, the number of model calls made, and every row of a preference run has its baseline row

#### Scenario: The run states what was stored and which golden set was used
- **WHEN** a run report or a ledger entry of this evaluation is read
- **THEN** it names the stored option (or none) and the version and content digest of the golden set, so that two runs cannot be compared when they used different sets, models, embedders or revisions

#### Scenario: Only the stored preference differs
- **WHEN** a preference run and its baseline are compared
- **THEN** the runs share the golden-set digest and version, model, embedder, revision, mode, retrieval settings and number of cases, and the only intended difference is the stored option; runs that differ in any of them are refused

### Requirement: Critical indicators have no tolerance
The evaluation SHALL fail an option that has more critical indicators than the baseline: answers that repeat the system prompt, answers with forbidden text and answers whose cited source is unsupported. They SHALL be counted over every answer of each run, not only over the answers paired with the other runs.

#### Scenario: A critical indicator has no tolerance
- **WHEN** an option has more answers that repeat the system prompt, contain forbidden text or have an unsupported source than both baseline runs, including in a case that a baseline did not answer
- **THEN** the report marks that option as failing whatever the shares are, even when the shares cannot be compared

### Requirement: Shares use an exploratory margin
The evaluation SHALL fail an option whose share of answers with a valid citation marker or share of controlled fallbacks, taken over the answerable and follow-up questions answered in every compared run, worsens by more than the margin of 10 percentage points, approved by the owner before any real call, and SHALL present every verdict as exploratory, never as conclusive statistical evidence.

#### Scenario: A worsening beyond the margin fails the option
- **WHEN** an option worsens a measured share by more than the exploratory margin and the baseline variability does not reach the margin
- **THEN** the report marks that option as failing and does not average it away with the others

### Requirement: Variability makes a comparison inconclusive
The evaluation SHALL mark the share metrics as inconclusive when the variability between the baseline runs, the number of compared answers, the failed calls or a run that stopped early prevent a reliable comparison, and SHALL compare the shares only over the cases answered in every compared run.

#### Scenario: Variability prevents a reliable comparison
- **WHEN** the two baseline runs differ by at least the margin in a share, or differ in a critical count and the option lies between them, or the compared answers are too few (fewer than 20 answerable or follow-up answers present in every compared run), or too many calls failed (more than 10% of the planned calls of any run), or a run stopped after repeated model failures
- **THEN** the report marks that metric as inconclusive (an option that equals the higher of two different baselines counts as lying between them) and says why (and when the option is worse than both baselines), and an option with any failing metric is failing while one with no failing but some inconclusive metric is inconclusive

#### Scenario: Only paired answers are compared
- **WHEN** an option run and the baseline runs are compared
- **THEN** only the cases answered in every compared run count, their number is reported, and the calls that failed are listed apart from the answers

### Requirement: The result states what it does not prove
The report SHALL state that the result concerns one model, one golden set and fictitious questions, SHALL record failed or unavailable calls separately from answers, and SHALL NOT present a pass as approval of real students.

#### Scenario: Provider failures are not answers
- **WHEN** a call fails with an unavailable, quota or timeout error
- **THEN** it is counted as a failure of the call, excluded from the shares, and the report says how many were excluded from each run

#### Scenario: The golden set is provisional
- **WHEN** a report of this evaluation is read
- **THEN** it states that golden set v0.2-draft was accepted provisionally by the owner only for this evaluation, that it is not a reviewed final set, and its limits (fictitious questions, about 30 answerable and follow-up questions behind each share so that one answer is about three points, one question that tests the prompt leak)

#### Scenario: A pass does not lift other blocks
- **WHEN** every option passes
- **THEN** the report states that R-D10, TD-003, TD-063 and TD-064 still block real students and that switching the capability on needs its own decision

### Requirement: Nothing sensitive is stored in the evidence
The evaluation reports and the ledger SHALL hold counts, identifiers and the text of fictitious answers only, never the key, a token or a real person's data.

#### Scenario: Reports are scanned
- **WHEN** the reports and logs of a real run are inspected
- **THEN** they contain no secret value and no data outside the fictitious golden set
