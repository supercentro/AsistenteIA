## ADDED Requirements

### Requirement: A partial refusal is visible
The detail of a run SHALL mark each partial refusal apart from answered cases and abstentions, show its scores as part of the means and, when it lost a reference answer, give that reason. It SHALL show no text of the case. A result recorded without the flag SHALL be shown as before.

#### Scenario: Partial refusal in the detail
- **WHEN** the administrator reads a run with a partial refusal
- **THEN** the case is marked as a partial refusal with its scores

#### Scenario: Earlier result
- **WHEN** an archived result without the flag is read
- **THEN** its figures and marks are the same as before

### Requirement: The screen shows why a case is missing
The assessment of a run SHALL show, for each lost answer and each missing case, whether it abstained, retrieved nothing, failed technically or has no recorded reason. It SHALL remain read only, for the administrator only, and SHALL NOT show any text of a case.

#### Scenario: Lost by retrieval
- **WHEN** a reference answer was lost because nothing was retrieved
- **THEN** the screen lists the case as a lost answer with that reason

#### Scenario: Technical absence
- **WHEN** a case is absent because its call failed
- **THEN** it is shown apart from the lost answers, with that reason

#### Scenario: Not an administrator
- **WHEN** a teacher or a student asks for the assessment
- **THEN** it is denied as before
