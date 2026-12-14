# llm-usage-metering Specification

## Purpose
Defines how the consumption of the language model is measured: what is recorded for each call, who may read it, how cost is estimated and how measuring behaves when it fails.

## Requirements

### Requirement: Each logical model call is recorded once without content or identity
With metering on, each model call of the chat SHALL produce at most one record with model, outcome, latency, attempts and the tokens the provider reported. The record SHALL NOT contain or reference a question, answer, fragment, user, subject, conversation or message.

#### Scenario: A successful answer is recorded
- **WHEN** the provider answers with usage figures
- **THEN** one record holds those tokens, the outcome and the latency

#### Scenario: Retries stay inside one record
- **WHEN** the provider fails twice and then answers
- **THEN** one record exists with three attempts

#### Scenario: A failed call is recorded without tokens
- **WHEN** the call ends in an error with no response from the model
- **THEN** one record holds the outcome and no token figure, and none is estimated

#### Scenario: A blocked or empty response keeps its figures
- **WHEN** the provider answers but the answer is refused or empty, and the response reports usage
- **THEN** one record holds the outcome `blocked` or `empty` with those tokens

#### Scenario: No call, no record
- **WHEN** a question retrieves no material and the model is not called
- **THEN** no record is written

#### Scenario: A refused turn still counts
- **WHEN** the model answered but the turn is then refused when it is stored
- **THEN** the record exists

### Requirement: Measuring never changes the chat
Measuring SHALL NOT change answers, status codes, error messages, retries or timeouts. A failure while recording SHALL be logged without content or parameters and SHALL NOT fail the request. With metering off, nothing is hooked or written.

#### Scenario: The record cannot be written
- **WHEN** the database refuses the record
- **THEN** the student receives the same answer and a fixed warning is logged

#### Scenario: Metering is off by default
- **WHEN** the setting is not set
- **THEN** the chat behaves as before and the table receives nothing

### Requirement: The records are read by the command and, as aggregates, for administrators
The application role SHALL insert records and read them, without their identifier, only to serve aggregates to an `admin`; it SHALL NOT update or delete them. The command-line role SHALL read and purge them; the worker SHALL have no access. No operation SHALL return individual records.

#### Scenario: The application cannot change records
- **WHEN** the application role updates or deletes a record, or reads its identifier
- **THEN** the database refuses

#### Scenario: Old records are purged
- **WHEN** the purge command runs
- **THEN** records older than the retention are deleted and newer ones remain

### Requirement: The report estimates cost and warns on budget thresholds
The report SHALL give calls, attempts, failures, latency and tokens per day and model, and SHALL label cost as an estimate computed from configured prices. Calls without token figures SHALL be counted apart. A passed threshold SHALL make the command exit non-zero.

#### Scenario: A price is missing
- **WHEN** a model has no configured price
- **THEN** its cost is shown as unknown, not as zero

#### Scenario: A cost limit that cannot be checked is not reported as respected
- **WHEN** a monthly cost limit is set and a call of the month has tokens but no configured price
- **THEN** the command says that the limit cannot be checked and exits non-zero

#### Scenario: A threshold is passed
- **WHEN** the attempts of a day exceed the configured limit
- **THEN** the command reports it and exits non-zero

### Requirement: A recorded call states its purpose
When metering is on, each record SHALL state whether the call was made for the chat or for practice questions, and the usage report command SHALL separate its figures by purpose. Records made before this rule SHALL count as chat. No content or identity SHALL be added.

#### Scenario: Generation is told apart from chat
- **WHEN** a practice-question generation and a chat answer are metered
- **THEN** the report shows them under different purposes

#### Scenario: Earlier records
- **WHEN** the report includes records made before the purpose existed
- **THEN** they are shown as chat
