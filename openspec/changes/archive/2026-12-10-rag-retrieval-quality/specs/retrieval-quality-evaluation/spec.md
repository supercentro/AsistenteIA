## Purpose
NOT TO BE SYNCED yet (2026-12-10): the comparison command described here still depends on production code that is not being published; see `closure.md` of the change.

Defines the reproducible, offline comparison of the retrieval of a conversation turn with and without the context of the previous turn, and the gate a contextual retrieval must pass before it can become the default.

## ADDED Requirements

### Requirement: The comparison is offline, paired and reproducible
The evaluation SHALL run the production retrieval path on the same golden set, the same fixture, the same embedder and the same settings for two arms (without and with the context of the previous turn), SHALL pair the results case by case, and SHALL record in its report the revision, the golden set version and digest, the embedder, the settings of both arms and the cases gained and lost. It SHALL make no call to a language model and SHALL NOT move the real-request ledger.

#### Scenario: Two runs give the same report
- **WHEN** the comparison runs twice on the same revision, golden set and embedder
- **THEN** the rankings, the metrics and the lists of gained and lost cases are identical

#### Scenario: No model call and no ledger movement
- **WHEN** the comparison runs
- **THEN** no provider client is built, no request is sent to a language model, the command offers no option for a model, a mode or a ledger, and the file of the ledger is byte-identical afterwards

#### Scenario: Rankings are compared by file and chunk index
- **WHEN** two runs are compared
- **THEN** the rankings are compared by (file, chunk index) and not by chunk identifier

#### Scenario: The baseline is measured again on the current revision
- **WHEN** the acceptance gate is evaluated
- **THEN** the "without context" arm is measured in the same run, not copied from an earlier report

### Requirement: The comparison reports the metrics that decide the gate
For follow-ups, for independent questions with no history, for independent questions asked after an unrelated turn and for unanswerable questions asked with a history, the report SHALL give, at the production top-k and threshold: Hit@1, Hit@3, Hit@5, MRR, the share refused, the precision of the kept chunks (the share of kept chunks that contain an accepted passage) and the number of cases per group, and SHALL list the cases whose result changed.

#### Scenario: Precision is reported
- **WHEN** a case keeps five chunks and two contain an accepted passage
- **THEN** its precision is 0.4 and the group figure is the mean over the cases that kept at least one chunk, with the count of cases that kept none reported apart

#### Scenario: A group too small to conclude is flagged
- **WHEN** a group has fewer than the minimum cases required by the gate
- **THEN** the report marks the group as inconclusive and the gate cannot pass on it

### Requirement: The acceptance gate is frozen, counted in cases and protects independent questions and refusals
The contextual retrieval SHALL be reported as meeting the gate only when every criterion fixed before any arm ran holds on the held-out part, each counted in cases. A group smaller than its minimum SHALL be inconclusive and SHALL NOT pass. Passing the gate SHALL NOT change the default by itself.

#### Scenario: Follow-ups must gain with a significant sign test
- **WHEN** the held-out follow-ups (at least 24) are compared
- **THEN** the cases gained minus the cases lost at Hit@5 is at least 5, the exact one-sided sign test is at most 0.05, Hit@1 is not worse and the precision of the kept chunks is at most 0.03 lower

#### Scenario: Independent questions may lose at most one case
- **WHEN** the independent questions asked after an unrelated turn (at least 12) are compared
- **THEN** at most 1 case is lost at Hit@5 and at most 1 at Hit@1

#### Scenario: Refusals may not grow by more than one case
- **WHEN** the unanswerable questions asked with a history (at least 10) are compared
- **THEN** at most 1 more case than the baseline keeps a chunk above the threshold, and the distribution of the best similarity is reported for both arms

#### Scenario: Latency is bounded
- **WHEN** the read phase is timed on the same machine for both arms
- **THEN** the median time for turns with a history is at most 30 ms above the baseline

#### Scenario: A regression on independent questions fails the gate
- **WHEN** an independent question asked after an unrelated turn loses its accepted passage with the context
- **THEN** the lost case is listed and, beyond the tolerated number, the gate fails

#### Scenario: A case without history must not move
- **WHEN** a case has no history
- **THEN** its ranked chunk identifiers are identical in both arms

#### Scenario: Isolation is still checked
- **WHEN** the comparison runs the cross-subject and not-enrolled cases
- **THEN** no chunk of another subject is returned and the denied cases stay denied in both arms

#### Scenario: The held-out part is used once
- **WHEN** the held-out part is run for a variant after it was run for another variant, or for another version of the set
- **THEN** the command refuses and measures nothing

#### Scenario: The development run cannot show held-out results
- **WHEN** the development part is run
- **THEN** no held-out case is loaded and none appears in the report

#### Scenario: The limit cases never decide
- **WHEN** a case belongs to the limit part
- **THEN** it is reported apart and takes part in no criterion and in no selection

#### Scenario: Passing does not switch the default
- **WHEN** every criterion holds
- **THEN** the report recommends and the default stays unchanged until the owner approves it
