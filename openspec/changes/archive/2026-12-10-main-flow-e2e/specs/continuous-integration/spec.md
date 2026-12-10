## ADDED Requirements

### Requirement: The privilege gate runs the browser flow against the restricted roles
The mandatory privilege job SHALL run the end-to-end test of the main flow on its verified cluster and SHALL fail on any failure, any skipped test or fewer tests than the declared minimum. No process of the run SHALL receive the administrator credentials, and the required status checks SHALL keep their names.

#### Scenario: A skipped end-to-end test fails the gate
- **WHEN** the end-to-end report contains a skipped test or too few tests
- **THEN** the job fails

#### Scenario: The processes receive only their own credentials
- **WHEN** the API, the worker and the command line are started
- **THEN** each gets the connection of its own role and none gets the administrator password

#### Scenario: The gate never calls an external model
- **WHEN** the job runs
- **THEN** no provider key is configured and the model and embedder are the substitutes
