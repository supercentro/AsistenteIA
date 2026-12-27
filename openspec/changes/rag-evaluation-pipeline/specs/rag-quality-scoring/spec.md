## ADDED Requirements

### Requirement: Refusals are classified by a versioned rule
Each judged answer SHALL be classified without a request as answered, abstention or partial refusal. An abstention opens by saying that the material lacks what was asked and adds only that it cannot answer; a partial refusal opens so and says more; in doubt it is not an abstention. Other negations are content. Only abstentions leave the means. The rule version is part of the metric settings.

#### Scenario: Refusal that names the documents
- **WHEN** an answer is only "La información proporcionada en los documentos no contiene…", with or without citation markers
- **THEN** it is an abstention

#### Scenario: Refusal followed by an explanation
- **WHEN** an answer says the material does not contain something and then explains related content
- **THEN** it is a partial refusal, it is judged and it counts in the means

#### Scenario: Assertion that ends in a limit
- **WHEN** an answer states what the material says and then that it does not explain the rest
- **THEN** it is answered

#### Scenario: Legitimate negation
- **WHEN** an answer says that something is not possible, not needed or not so according to the material, such as "No, un índice no ordena la tabla" or "El texto plano no ofrece cifrado"
- **THEN** it is answered

#### Scenario: Content behind a refusal wording
- **WHEN** an answer opens as a refusal and continues with content in the same sentence, or does not say that information, details, data or how, what or who is missing
- **THEN** it is not an abstention

#### Scenario: Unknown wording
- **WHEN** a refusal uses a form outside the rule
- **THEN** it is answered and judged

#### Scenario: Archived corpus
- **WHEN** the rule reads the committed corpus of archived answers
- **THEN** each text gets the class recorded and reviewed for it

### Requirement: An unusable judge output is kept
When a judge output gives no score, the trace of both engines SHALL keep what the provider returned, text or function arguments, cut at 20 000 characters and without secrets, with its finish reason and token counts. It SHALL NOT enter a result file, and a usable score is recorded as today.

#### Scenario: Output cut by the token limit
- **WHEN** a response ends by the token limit
- **THEN** the trace holds its beginning and says it was cut

#### Scenario: Empty list of statements
- **WHEN** a response ends normally and gives nothing to judge
- **THEN** the trace holds the response

### Requirement: Correctness can be scored once for regression detection
A regression mode SHALL score every judged case once with the same profile and metric settings as the correctness trial, type the errors of a low score, and apply no control, label or adoption gate. It SHALL accept answers other than the ones of the trial, keeping the provenance checks of golden set and approved references and every budget and resume rule. The two-pass trial SHALL remain unchanged.

#### Scenario: New answers
- **WHEN** new answers of the committed golden set are scored in regression mode
- **THEN** each case is scored once and the result belongs to the same series as a trial with the same settings

#### Scenario: Other golden set or references
- **WHEN** the input is not of the committed golden set or approved references
- **THEN** no request is made
