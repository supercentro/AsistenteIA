# ai-quality-dashboard Specification

## Purpose
Lets an administrator read, compare and inspect the stored judged evaluation results of the fictitious golden set, without running any evaluation.

## Requirements

### Requirement: Only an administrator reads quality results
The quality operations SHALL be admitted only to an authenticated `admin` of an installation with the setting on. The role SHALL be checked before the setting. They SHALL only read.

#### Scenario: Not signed in
- **WHEN** a request has no valid token
- **THEN** the answer is 401

#### Scenario: Student or teacher
- **WHEN** a student or a teacher calls a quality operation, with the setting on or off
- **THEN** the answer is 403 and no result is read

#### Scenario: Setting off
- **WHEN** an administrator calls a quality operation with the setting off
- **THEN** the answer is 404

### Requirement: Stored results without any model call
The system SHALL serve only results stored with the application. No quality operation or screen SHALL call a model or an evaluation engine, write data or return the text of a question, answer, reference or source fragment.

#### Scenario: Opening the screen
- **WHEN** an administrator opens any tab
- **THEN** no request reaches a model provider and no evaluation consumption is added

#### Scenario: Unreadable result
- **WHEN** a listed result is missing, malformed or of another schema version, or the list itself is
- **THEN** the other results are served, the answer says how many could not be read, no 500 is returned and the log holds no file content

#### Scenario: Impossible value
- **WHEN** a listed result holds a well-shaped value that cannot be real, such as the date 2026-13-45
- **THEN** that result counts as unreadable and the others are served

#### Scenario: Unknown or malformed run identifier
- **WHEN** a run identifier is not found
- **THEN** the answer is 404, and 422 when it is not a well-formed identifier

### Requirement: Summary figures follow the reading rules
The summary SHALL show, per engine, the means of the answered cases with their scored and total counts, under the names Fidelidad, Relevancia, Cobertura de referencia and Corrección experimental. It SHALL state that the evaluation is experimental, neither general accuracy nor human validation, and on fictitious data.

#### Scenario: Current results
- **WHEN** the two stored runs are shown
- **THEN** the summary shows 32 evaluated cases, 28 of 32 answered, 4 abstentions and 2 runs, with the figures of the files

#### Scenario: Means of different engines
- **WHEN** both engines are on screen
- **THEN** they are shown apart and no difference or combined figure between them is computed

#### Scenario: Value not available
- **WHEN** a metric is not scored or a value was never recorded, such as generation latency
- **THEN** it reads «Sin puntuar» or «No disponible», never 0

#### Scenario: Consumption
- **WHEN** consumption is shown
- **THEN** judge requests, input and output tokens and recorded retries appear per run, labelled as judge requests and not generator requests

### Requirement: Abstentions are reported apart
Abstentions SHALL be counted and listed apart from the answered cases. The DeepEval score of an abstention SHALL NOT be returned or shown as a result.

#### Scenario: DeepEval abstention
- **WHEN** the detail of an abstention of a DeepEval run is read
- **THEN** its score is null and marked as withheld because it is an abstention

#### Scenario: RAGAS abstention
- **WHEN** the detail of an abstention of a RAGAS run is read
- **THEN** its scores are shown, marked as an abstention and outside the means

### Requirement: Runs and their history
The interface SHALL list the runs by date, mark the baseline of each engine and show the history of each metric per engine, with a table equivalent to every chart.

#### Scenario: One run per engine
- **WHEN** an engine has a single run
- **THEN** its history shows that one point and no trend is stated

#### Scenario: Runs that cannot be compared
- **WHEN** an engine has runs that differ in any field that decides comparability
- **THEN** its history shows one series per group of comparable runs, the list of runs says the series of each, and no series joins them

#### Scenario: Two runs of one engine on the same date
- **WHEN** two runs of an engine have the same date
- **THEN** every place that names a run by its date also shows part of its identifier

#### Scenario: No run
- **WHEN** no result can be served
- **THEN** an empty state is shown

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

### Requirement: Case detail
The interface SHALL show, for a chosen run, each case with its identifier, kind, scores, not-scored reasons, error types and abstention flag, and SHALL filter by abstention, with error types and not scored.

#### Scenario: Filter
- **WHEN** a filter is chosen
- **THEN** only the matching cases are listed and their number is announced

#### Scenario: No classification is not "no error"
- **WHEN** the errors of a case were not classified: the engine classifies none, as RAGAS, or the classification of that case failed
- **THEN** the case reads «No se clasifica» or «Sin clasificar», never «Ninguno», and a failed classification counts for the filter with errors

#### Scenario: Judge error type on an abstention
- **WHEN** an abstention carries the type `wrong_abstention`
- **THEN** it is described as an abstention where a reference answer exists, without saying the generator was at fault

### Requirement: Accessible in both themes
The screen SHALL work in the light and dark themes, from the keyboard, on narrow and wide windows, and SHALL NOT convey information by colour alone.

#### Scenario: Keyboard tabs
- **WHEN** focus is on a tab and an arrow key is pressed
- **THEN** the neighbouring tab is selected and its panel shown

#### Scenario: Dark theme
- **WHEN** the dark theme is chosen
- **THEN** every part of the screen uses the dark tokens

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
