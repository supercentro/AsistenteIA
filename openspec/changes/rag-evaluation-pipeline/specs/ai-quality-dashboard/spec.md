## ADDED Requirements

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
