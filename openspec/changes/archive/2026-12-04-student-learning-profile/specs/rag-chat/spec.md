# Spec Delta

## ADDED Requirements

### Requirement: Stored explanation preferences add only constant sentences about form
When the capability is on and the student has stored preferences for the subject, the system prompt SHALL carry one extra paragraph after the existing grounding rules and before the context block. It SHALL consist only of constant sentences chosen by value from a closed table, and SHALL state that the preferences concern form only and that the grounding, context and citation rules prevail.

#### Scenario: Preferences
- **WHEN** the student stored `brief` and `step_by_step`
- **THEN** the system prompt starts with the unchanged grounding text, then holds the two constant sentences outside the context block, and only those

#### Scenario: Stored text cannot reach the prompt
- **WHEN** any value is stored or sent
- **THEN** the prompt can only contain the sentences of the closed table, never the stored or the typed value

### Requirement: The constant sentences add no outside knowledge and cannot be read as citations
No constant sentence SHALL ask the model to use knowledge outside the provided context, and none SHALL contain a number between square brackets or any text that the citation pattern reads as a marker, so that asking for steps or examples cannot add or confuse a citation.

#### Scenario: Every sentence is checked
- **WHEN** each sentence of the table is read with the citation pattern of the chat
- **THEN** no marker is found and none says to use anything beyond the context

#### Scenario: A step-by-step answer
- **WHEN** the model is asked for steps
- **THEN** the sentence tells it to use words such as first, then and finally, asks not to number the steps with square brackets and to keep marking the context blocks used

### Requirement: Without stored preferences the prompt is unchanged
Without stored preferences for the subject, or with the capability off, the messages sent to the model SHALL be identical to those of the release before this change.

#### Scenario: No preferences
- **WHEN** the student has no stored preference for the subject, or the capability is off
- **THEN** the messages sent to the model are identical to those of the previous release

#### Scenario: Rows while the capability is off
- **WHEN** rows exist and the capability is off
- **THEN** the messages are those built without preferences

### Requirement: A failed read of the preferences is a failure of the turn
The read of the stored preferences SHALL follow the classification of the other reads of the turn: a database failure SHALL be answered as such (500 or 503), SHALL NOT be swallowed, and SHALL NOT make the turn continue as if the student had no preferences. Failures of the model and of the vector search SHALL be classified exactly as before.

#### Scenario: The read fails
- **WHEN** the database fails while the preferences are read
- **THEN** the response is the documented 500 or 503, nothing is stored and the model is not called

#### Scenario: Model failure with preferences
- **WHEN** the provider fails during a turn with stored preferences
- **THEN** the response is the same 502 as without preferences and nothing is stored

#### Scenario: Vector-search failure
- **WHEN** the vector search fails during a turn with stored preferences
- **THEN** the response is the same 503 as without preferences

### Requirement: Preferences do not touch retrieval, sources, storage or cost
Preferences SHALL NOT enter the retrieval query, the history, the stored messages, the stored sources, the response body or the no-material answer, and SHALL NOT add a model call. The sources of an answer SHALL still be selected from the markers the answer carries.

#### Scenario: Retrieval unchanged
- **WHEN** a question is asked with and without preferences
- **THEN** the text embedded and the chunks retrieved are the same

#### Scenario: No material
- **WHEN** nothing relevant is retrieved
- **THEN** the controlled no-material answer is returned without calling the model, with or without preferences

#### Scenario: Citations
- **WHEN** an answer is generated with preferences
- **THEN** its sources are selected by the same rule and stored as before

#### Scenario: One call per turn
- **WHEN** a turn is answered with preferences
- **THEN** the model is called exactly once

#### Scenario: Changed while the answer is generated
- **WHEN** the student replaces or deletes the preferences while an answer is in flight
- **THEN** that turn keeps the preferences read at its start and the next turn uses the new ones
