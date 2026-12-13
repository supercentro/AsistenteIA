# Spec Delta

## ADDED Requirements

### Requirement: A failing provider costs a bounded wait and a bounded number of requests
For one question the service SHALL send at most the configured number of requests to the provider (2 by default, from 1 to 6), and SHALL stop waiting when the configured timeout has passed since the call began, retries included. Both cases SHALL answer as the existing provider failure.

#### Scenario: Persistent rate limit
- **WHEN** the provider answers 429 to every request
- **THEN** at most 2 requests are sent, the endpoint returns 502 `LLM_UNAVAILABLE` and nothing is stored

#### Scenario: Isolated server error
- **WHEN** the provider answers 503 once and then answers
- **THEN** the student receives the answer

#### Scenario: Slow provider
- **WHEN** the provider does not answer and retries would exceed the configured timeout
- **THEN** the endpoint returns 502 `LLM_UNAVAILABLE` once the timeout has passed

#### Scenario: Invalid setting
- **WHEN** the configured number of attempts is outside 1 to 6
- **THEN** the application refuses to start and names the setting
