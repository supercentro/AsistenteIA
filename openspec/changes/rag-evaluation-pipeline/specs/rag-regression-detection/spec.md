## MODIFIED Requirements

### Requirement: A lost answered case is a regression
Classes rank answered above partial refusal above abstention. A run SHALL read `regression` when a case is recorded in the run in a lower class than in the reference, or, not abstained in the reference, as absent because retrieval returned nothing for it. The averages, the number of newly answered cases, the calibration state and other missing cases SHALL NOT change this.

#### Scenario: Better means with fewer answers
- **WHEN** a case that the reference answered becomes an abstention and every mean rises
- **THEN** the run reads `regression` and lists that case

#### Scenario: Same number of answers, other cases
- **WHEN** one answered case is lost and one abstention becomes an answer
- **THEN** the run reads `regression` and lists both, the second as gained

#### Scenario: Answer turned into a partial refusal
- **WHEN** a case that the reference answered becomes a partial refusal, with good scores
- **THEN** the run reads `regression` and lists the case with that reason

#### Scenario: Partial refusal turned into an abstention
- **WHEN** a case that the reference partly refused becomes an abstention
- **THEN** the run reads `regression`

#### Scenario: Nothing retrieved
- **WHEN** a case that the reference answered is recorded as absent because nothing was retrieved
- **THEN** the run reads `regression` and lists the case with that reason

### Requirement: A technical gap is not an observed regression
A case of the reference that is absent from the run for a technical or unrecorded reason, or a score missing because it could not be obtained, SHALL NOT count as a lost answer or as a drop. The run SHALL list them apart with the recorded reason, state that it is incomplete and SHALL NOT be declared a regression for them alone.

#### Scenario: Run cut by the provider
- **WHEN** a run lacks several reference cases because their calls failed and every case it holds equals the reference
- **THEN** it reads `incomplete`, lists the missing cases with their reason and names no lost answer

#### Scenario: Reason not recorded
- **WHEN** a run without absence records lacks a reference case
- **THEN** the case is listed as missing with no reason

#### Scenario: Observed loss in a partial run
- **WHEN** a run lacks a case and another answered case of the reference is an abstention
- **THEN** it reads `regression`, is also marked incomplete and lists each case under its own cause

### Requirement: New answers and the reference are covered too
A run SHALL also read `incomplete`, unless it reads `regression`, when a case it newly answers lacks a score for a compared metric, when an answered case of the reference lacks one, or when the reference does not hold a case that is expected for its golden set or that another run of its series holds. A gap of the reference SHALL be listed apart from the gaps of the run.

#### Scenario: New answer without score
- **WHEN** a case that the reference abstained on is answered by the run without a score
- **THEN** the run reads `incomplete` and lists the case and the metric

#### Scenario: Reference with an unscored answer
- **WHEN** an answered case of the reference lacks a score for a compared metric
- **THEN** no run compared with it reads `ok`, and the case and metric are listed as a gap of the reference

#### Scenario: Reference with fewer cases
- **WHEN** a run of the series holds a case that the reference does not hold
- **THEN** no run compared with that reference reads `ok`, and the case is listed as missing from the reference

#### Scenario: Short reference with no other run
- **WHEN** the reference lacks an expected case of its golden set and no other run holds it
- **THEN** no run compared with it reads `ok`, and the case is listed as missing from the reference

#### Scenario: Unknown golden set
- **WHEN** no expected case list exists for the golden set of a series
- **THEN** no run of that series reads `ok`

### Requirement: Uncalibrated thresholds are never satisfactory
A series and metric are calibrated only with a recorded calibration: noise, threshold of the mean drop and at least three distinct measurement runs. Without it for every compared metric, a run with no other finding SHALL read `uncalibrated`, never `ok`. No default threshold SHALL be assumed. Every shipped calibration SHALL be reproducible from the shipped files of its measurement runs.

#### Scenario: No calibration
- **WHEN** a run equals its reference case by case and nothing is calibrated
- **THEN** it reads `uncalibrated`

#### Scenario: Invalid calibration entry
- **WHEN** a calibration entry is malformed or has fewer than three distinct measurement runs
- **THEN** it is ignored, the series is uncalibrated and the runs are still served

#### Scenario: Figures that do not follow from the runs
- **WHEN** a shipped entry differs from what its measurement runs give
- **THEN** the automated suite fails

### Requirement: Calibrated figures decide the rest
With complete coverage, no lost answer and calibration, a run SHALL read `regression` when a paired mean drops by more than its threshold, else `review` when a case score drops by more than the noise or a case is newly answered, else `ok`. The mean threshold SHALL NOT be applied to an incomplete run: it was calibrated over all the cases.

#### Scenario: Drop beyond the threshold
- **WHEN** a calibrated paired mean drops by more than its threshold
- **THEN** the run reads `regression`

#### Scenario: Low mean over a partial run
- **WHEN** an incomplete run has a paired mean below the threshold and no lost answer
- **THEN** it reads `incomplete`, shows the mean and lists the case drops

#### Scenario: One case drops
- **WHEN** one case drops more than the noise and the mean stays within the threshold
- **THEN** the run reads `review` and lists the case

#### Scenario: New answer
- **WHEN** a case that the reference abstained on or partly refused is answered and scored and nothing else is worse
- **THEN** the run reads `review` and lists the case as gained

#### Scenario: Paired means
- **WHEN** a case is of one class in the reference and another in the run
- **THEN** it is in no paired mean and is listed as lost or gained

#### Scenario: Differences within the noise
- **WHEN** no case drops more than the noise and no case is newly answered
- **THEN** the run reads `ok`
