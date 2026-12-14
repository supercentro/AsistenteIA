# Spec Delta

## ADDED Requirements

### Requirement: A recorded call states its purpose
When metering is on, each record SHALL state whether the call was made for the chat or for practice questions, and the usage report command SHALL separate its figures by purpose. Records made before this rule SHALL count as chat. No content or identity SHALL be added.

#### Scenario: Generation is told apart from chat
- **WHEN** a practice-question generation and a chat answer are metered
- **THEN** the report shows them under different purposes

#### Scenario: Earlier records
- **WHEN** the report includes records made before the purpose existed
- **THEN** they are shown as chat
