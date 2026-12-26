# rag-regression-detection Specification

## Purpose
Decides whether an evaluation of the RAG on the fictitious golden set got worse than its reference, without hiding lost cases behind better averages.

## Requirements

### Requirement: Judged runs are assessed against the reference of their series
Each stored judged run SHALL be assessed only against the reference run of its own comparability series. The reference run SHALL read `reference`. A run of a series without reference SHALL read `not_comparable`, naming the differing fields, when its engine has a reference in another series, and `no_reference` otherwise.

#### Scenario: Another series
- **WHEN** a run differs from the reference of its engine in the judge model
- **THEN** it reads `not_comparable`, names that field and holds no differences

#### Scenario: Unreadable reference
- **WHEN** the reference run of a series cannot be read
- **THEN** no run of that series reads `ok`, and no 500 is returned

### Requirement: A lost answered case is a regression
A run SHALL read `regression` when a case answered in the reference is recorded in the run as an abstention. The averages, the number of newly answered cases, the calibration state and other missing cases SHALL NOT change this.

#### Scenario: Better means with fewer answers
- **WHEN** a case that the reference answered becomes an abstention and every mean rises
- **THEN** the run reads `regression` and lists that case

#### Scenario: Same number of answers, other cases
- **WHEN** one answered case is lost and one abstention becomes an answer
- **THEN** the run reads `regression` and lists both, the second as gained

### Requirement: A technical gap is not an observed regression
A case of the reference that is absent from the run, or a score missing because it could not be obtained, SHALL NOT count as a lost answer or as a drop. The run SHALL list them apart, state that it is incomplete and SHALL NOT be declared a regression for them alone.

#### Scenario: Run cut by the provider
- **WHEN** a run lacks several reference cases and every case it holds equals the reference
- **THEN** it reads `incomplete`, lists the missing cases and names no lost answer

#### Scenario: Observed loss in a partial run
- **WHEN** a run lacks a case and another answered case of the reference is an abstention
- **THEN** it reads `regression`, is also marked incomplete and lists each case under its own cause

### Requirement: Means are compared over the same cases
Each mean compared SHALL be computed over the cases answered and scored in both runs, and SHALL state how many they are. Abstentions SHALL take no part in it.

#### Scenario: Unequal coverage
- **WHEN** the run lacks a low-scored case that the reference scored
- **THEN** neither mean of the comparison includes that case

### Requirement: An incomplete run is never satisfactory
A run SHALL read `incomplete`, unless it reads `regression`, when a reference case is absent from it, a case answered in both runs lacks a score that the reference has, or the reference scored no case of one of its metrics.

#### Scenario: One score missing
- **WHEN** one answered case of the run has no score for a metric the reference scored and everything else is equal
- **THEN** the run reads `incomplete` and lists the case and the metric

### Requirement: New answers and the reference are covered too
A run SHALL also read `incomplete`, unless it reads `regression`, when a case it newly answers lacks a score for a compared metric, when an answered case of the reference lacks one, or when the reference does not hold a case that another run of its series holds. A gap of the reference SHALL be listed apart from the gaps of the run.

#### Scenario: New answer without score
- **WHEN** a case that the reference abstained on is answered by the run without a score
- **THEN** the run reads `incomplete` and lists the case and the metric

#### Scenario: Reference with an unscored answer
- **WHEN** an answered case of the reference lacks a score for a compared metric
- **THEN** no run compared with it reads `ok`, and the case and metric are listed as a gap of the reference

#### Scenario: Reference with fewer cases
- **WHEN** a run of the series holds a case that the reference does not hold
- **THEN** no run compared with that reference reads `ok`, and the case is listed as missing from the reference

### Requirement: Uncalibrated thresholds are never satisfactory
A series and metric are calibrated only with a recorded calibration: noise, threshold of the mean drop and at least two distinct measurement runs. Without it for every compared metric, a run with no other finding SHALL read `uncalibrated`, never `ok`. No default threshold SHALL be assumed.

#### Scenario: No calibration
- **WHEN** a run equals its reference case by case and nothing is calibrated
- **THEN** it reads `uncalibrated`

#### Scenario: Invalid calibration entry
- **WHEN** a calibration entry is malformed or has fewer than two distinct measurement runs
- **THEN** it is ignored, the series is uncalibrated and the runs are still served

### Requirement: Calibrated figures decide the rest
With complete coverage, no lost answer and calibration, a run SHALL read `regression` when a paired mean drops by more than its threshold, else `review` when a case score drops by more than the noise, else `ok`. The mean threshold SHALL NOT be applied to an incomplete run: it was calibrated over all the cases.

#### Scenario: Drop beyond the threshold
- **WHEN** a calibrated paired mean drops by more than its threshold
- **THEN** the run reads `regression`

#### Scenario: Low mean over a partial run
- **WHEN** an incomplete run has a paired mean below the threshold and no lost answer
- **THEN** it reads `incomplete`, shows the mean and lists the case drops

#### Scenario: One case drops
- **WHEN** one case drops more than the noise and the mean stays within the threshold
- **THEN** the run reads `review` and lists the case

#### Scenario: Differences within the noise
- **WHEN** no case drops more than the noise
- **THEN** the run reads `ok`

### Requirement: Retrieval is checked case by case against a committed reference
A command SHALL compare a retrieval-only evaluation report with a committed reference of per-case outcomes. It SHALL call no model provider and write nothing to the database. It SHALL exit with a different code for `ok`, `regression`, `review`, `incomplete`, `uncalibrated` and refused. A case without outcome SHALL NOT count as a lost source.

#### Scenario: A lost source
- **WHEN** a case that reached an accepted source no longer reaches any, while the aggregate hit rate rises
- **THEN** the result is `regression` and names the case

#### Scenario: Refusal and leak changes
- **WHEN** an answerable case is newly refused, an unanswerable case newly passes the threshold, a denied case is no longer denied or a chunk of another subject is returned
- **THEN** the result is `regression`

#### Scenario: Lower rank
- **WHEN** an accepted source is still reached at a worse rank and nothing else is worse
- **THEN** the result is `review`

#### Scenario: Configuration change
- **WHEN** top-k, threshold or embedding model differ from the reference
- **THEN** the cases are compared and the differences are listed

#### Scenario: Not comparable
- **WHEN** the golden set digest or the embedder kind differ, or the file is not a retrieval report
- **THEN** the command refuses and compares nothing

#### Scenario: Missing case
- **WHEN** a case of the golden set or of the reference has no outcome and nothing observed is worse
- **THEN** the result is `incomplete` and names it

#### Scenario: Observed loss and missing case
- **WHEN** one case lost its source and another has no outcome
- **THEN** the result is `regression`, also reports the run as incomplete and names each apart

### Requirement: The retrieval reference proves it is repeatable
A reference SHALL be written only from two reports of separate runs with identical per-case outcomes and identity. A reference without that record SHALL give `uncalibrated`, never `ok`. No command SHALL replace a reference unless asked to.

#### Scenario: Unstable measurement
- **WHEN** the two reports differ in the outcome of any case
- **THEN** no reference is written and the differing cases are named

#### Scenario: Reference without repetition record
- **WHEN** the reference lacks the record of two identical runs
- **THEN** an otherwise equal report gives `uncalibrated`
