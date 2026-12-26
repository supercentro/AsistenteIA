## ADDED Requirements

### Requirement: Correctness can be scored once for regression detection
A regression mode SHALL score every judged case once with the same profile and metric settings as the correctness trial, type the errors of a low score, and apply no control, label or adoption gate. It SHALL accept answers other than the ones of the trial, keeping the provenance checks of golden set and approved references and every budget and resume rule. The two-pass trial SHALL remain unchanged.

#### Scenario: New answers
- **WHEN** new answers of the committed golden set are scored in regression mode
- **THEN** each case is scored once and the result belongs to the same series as a trial with the same settings

#### Scenario: Other golden set or references
- **WHEN** the input is not of the committed golden set or approved references
- **THEN** no request is made
