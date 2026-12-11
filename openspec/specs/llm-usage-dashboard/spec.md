# llm-usage-dashboard Specification

## Purpose
Defines who may see the aggregated figures of language model usage, what is shown, with which filters and budget states, and how the capability stays hidden when it is off.

## Requirements

### Requirement: Only an administrator reads the usage figures
The usage figures SHALL be returned only to an authenticated account whose stored role is `admin`.

#### Scenario: A student or a teacher asks
- **WHEN** a student or a teacher requests the figures, with the capability on or off
- **THEN** the response is 403 and no figure is returned

#### Scenario: No session
- **WHEN** the request has no valid token
- **THEN** the response is 401

#### Scenario: The screen is opened by another role
- **WHEN** a student or a teacher opens the dashboard route
- **THEN** the "not allowed" view is shown and the figures are not requested

### Requirement: The figures are aggregates by day and model
The response SHALL give model calls, failures, errors by outcome, retries, tokens, estimated cost and latency by UTC day and model. It SHALL NOT return stored records, record identifiers or times of day, and SHALL NOT identify a person, subject or conversation. No minimum group applies: a day and model with a single call give the figures of that call. Unknown tokens, attempts or prices SHALL be given as unknown, never as zero, and cost SHALL be labelled an estimate.

#### Scenario: Same figures as the command
- **WHEN** the same records and prices are read by the command and by the endpoint
- **THEN** the figures per day and model are equal

#### Scenario: Calls without figures
- **WHEN** some calls have no tokens or no attempt count
- **THEN** they are counted apart and no value is estimated for them

#### Scenario: No records
- **WHEN** the range has no records
- **THEN** the screen says there is no data and draws no figure

### Requirement: The figures can be filtered by date and model
The operation SHALL accept a range of UTC days within the retention and an optional model name, with the last 30 days by default.

#### Scenario: A range and a model
- **WHEN** the administrator filters by dates and model
- **THEN** only the matching days and model are counted

#### Scenario: An invalid filter
- **WHEN** the range is reversed, malformed, outside the retention or in the future, or the model name is too long or has control characters
- **THEN** the response is 422 and nothing is read

### Requirement: The budget status is shown without blocking the chat
The response SHALL give the provider requests of the current UTC day and the estimated cost of the current month against the configured limits, independently of the filters, as within, passed, not configured or cannot be checked. A limit SHALL be within only when the recorded calls suffice to check it, and passed when their known consumption exceeds it. It SHALL NOT change the behaviour of the chat.

#### Scenario: A limit is passed
- **WHEN** the requests of the day exceed the limit
- **THEN** the status says passed and the chat keeps answering

#### Scenario: A cost that cannot be checked
- **WHEN** a monthly cost limit is set and a model used this month has no price
- **THEN** the status says it cannot be checked, not that it is within

#### Scenario: A call of today without an attempt count
- **WHEN** the known requests of the day do not exceed the limit and a call of today has no attempt count
- **THEN** the daily status says it cannot be checked

#### Scenario: A call of the month without both token counts
- **WHEN** the known cost of the month does not exceed the limit and a call of the month lacks input or output tokens that have a price
- **THEN** the monthly status says it cannot be checked

#### Scenario: Passed although some consumption is unknown
- **WHEN** the known consumption exceeds a limit and some call has unknown figures
- **THEN** that status says passed

#### Scenario: Metering is off
- **WHEN** the chat is not recording its calls and a limit is configured and not passed by the recorded ones
- **THEN** the status says it cannot be checked, and the screen says that current calls are not recorded

#### Scenario: No limit
- **WHEN** no limit is configured
- **THEN** the status says not configured

### Requirement: Charts have an equivalent in text
Every chart SHALL have a table of the same values reachable by keyboard and screen reader, and SHALL show an unknown value as a gap with its label.

#### Scenario: A day with unknown cost
- **WHEN** a day has no known cost
- **THEN** neither the chart nor the table shows zero for it

### Requirement: The dashboard is off by default
With the server setting off, the operation SHALL answer 404 to an administrator, and with the interface setting off the screen and its link SHALL NOT be offered.

#### Scenario: The setting is off
- **WHEN** an administrator requests the figures
- **THEN** the response is 404
