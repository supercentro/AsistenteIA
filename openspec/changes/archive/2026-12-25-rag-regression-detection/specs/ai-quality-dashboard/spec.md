# Spec Delta

## ADDED Requirements

### Requirement: Runs show their assessment
Each run returned by the quality operations SHALL carry its assessment (`rag-regression-detection`), and the screen SHALL show it in words with its reasons: lost and gained answers, then apart the missing cases and scores, those of the reference named as such, differing fields and calibration state. A run that is incomplete SHALL say «Ejecución incompleta», also next to «Regresión». `ok` SHALL read «Sin regresión detectada», never as an approval.

#### Scenario: Current data
- **WHEN** the two shipped runs are shown
- **THEN** both read «Referencia» and «Umbrales sin calibrar», and nothing reads as satisfactory

#### Scenario: A higher mean is not read alone
- **WHEN** a history holds a run with a higher mean and lost answers
- **THEN** its row and its chart point carry «Regresión», and its answered count is shown beside the mean

#### Scenario: Partial run in the history
- **WHEN** a history holds an incomplete run
- **THEN** its row and its chart point say so, and its answered and missing counts are shown beside the mean

#### Scenario: Technical failure is not shown as regression
- **WHEN** a run only lacks cases or scores
- **THEN** it reads «Ejecución incompleta», never «Regresión», and names what is missing

#### Scenario: Not by colour alone
- **WHEN** a status is shown in either theme
- **THEN** its text says it without relying on colour

## MODIFIED Requirements

### Requirement: Only compatible runs are compared
Two runs SHALL be compared only when engine, engine version, judge model, golden set digest, reference digest, metric settings and endpoint kind are equal. Otherwise the differing fields SHALL be named and no difference computed. A changed case score SHALL be called «Para revisar», never a confirmed regression; the word «Regresión» SHALL be used only for the assessment of a run.

#### Scenario: Compatible runs
- **WHEN** a case differs by more than the calibrated noise of its metric and series, zero if none, or is no longer scored
- **THEN** it is listed for review with both values

#### Scenario: A DeepEval case that becomes an abstention
- **WHEN** a case of a DeepEval run is an abstention on either side
- **THEN** it takes no part in the list, its abstention score is not shown, and the coverage of the means says that the cases differ

#### Scenario: Coverage of the compared means
- **WHEN** two compatible runs are compared
- **THEN** each mean shows how many cases it scored of how many, and the screen warns when the two means were not computed over the same cases

#### Scenario: Incompatible runs
- **WHEN** any of those fields differ
- **THEN** the answer names them and holds no differences

#### Scenario: Same run twice
- **WHEN** baseline and run are the same identifier
- **THEN** the answer is 422

#### Scenario: Nothing to compare
- **WHEN** no engine has two runs
- **THEN** the screen says there are no compatible runs yet and that only runs of one engine are compared
