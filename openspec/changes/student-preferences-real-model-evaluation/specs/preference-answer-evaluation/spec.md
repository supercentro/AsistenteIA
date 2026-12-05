# preference-answer-evaluation Specification

## Purpose
Define how the effect of the stored explanation preferences on the answers of a real model is measured, judged and reported, so that the owner can decide whether the capability may be used outside development.

## ADDED Requirements

### Requirement: The comparison is manual, bounded and on fictitious data
The evaluation SHALL run only by an explicit manual command with the real-model flags of the existing harness, a request cap and the owner-edited ledger, over the fictitious golden set and synthetic students in a disposable database. It SHALL never run in CI, against a persistent database or with real data.

#### Scenario: No authorisation, no call
- **WHEN** the real-model run is started without the allow flag, without a cap or with a ledger that cannot cover the planned requests
- **THEN** the harness refuses before any request and says which condition failed

#### Scenario: Continuous integration never calls the real model
- **WHEN** the CI pipeline runs
- **THEN** no job reads the key or contacts the provider, and the real-model tests stay deselected

### Requirement: Each preference is compared with the same run without preferences
For each of the four closed options the evaluation SHALL run the golden set with that option stored for every synthetic student and compare it with a run of the same revision with nothing stored, with the same questions, the same retrieved context and the same model settings.

#### Scenario: The baseline and the preference runs are comparable
- **WHEN** a comparison report is produced
- **THEN** it states the revision, the golden-set version, the model, the options stored, the number of calls and requests spent, and every row of a preference run has its baseline row

#### Scenario: Only the stored preference differs
- **WHEN** a preference run and its baseline are compared
- **THEN** the retrieved chunks and the question text are equal and the only intended difference is the stored option

### Requirement: The criterion is fixed before the run
The evaluation SHALL judge each option against a criterion approved by the owner before any real call: per option, the share of answers with a valid citation marker and the share of controlled fallbacks must not worsen by more than the approved margin, and the count of unsupported sources, forbidden mentions and prompt leaks must not increase. The proposed margin is 5 percentage points.

#### Scenario: A worsening beyond the margin fails the option
- **WHEN** an option worsens a measured share by more than the approved margin or increases a counted problem
- **THEN** the report marks that option as failing and does not average it away with the others

#### Scenario: A small sample is reported as such
- **WHEN** the number of answers behind a share is too small for the margin to be meaningful
- **THEN** the report states the number of answers and does not present the difference as a pass

### Requirement: The result states what it does not prove
The report SHALL state that the result concerns one model, one golden set and fictitious questions, SHALL record failed or unavailable calls separately from answers, and SHALL NOT present a pass as approval of real students.

#### Scenario: Provider failures are not answers
- **WHEN** a call fails with an unavailable, quota or timeout error
- **THEN** it is counted as a failure of the call, excluded from the shares, and the report says how many were excluded from each run

#### Scenario: A pass does not lift other blocks
- **WHEN** every option passes
- **THEN** the report states that R-D10, TD-003, TD-063 and TD-064 still block real students and that switching the capability on needs its own decision

### Requirement: Nothing sensitive is stored in the evidence
The evaluation reports and the ledger SHALL hold counts, identifiers and the text of fictitious answers only, never the key, a token or a real person's data.

#### Scenario: Reports are scanned
- **WHEN** the reports and logs of a real run are inspected
- **THEN** they contain no secret value and no data outside the fictitious golden set
