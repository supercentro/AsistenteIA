# Spec Delta

## ADDED Requirements

### Requirement: The model is asked for a structured answer
A generation call SHALL ask the provider for an answer that follows a fixed structure describing a list of questions. The answer SHALL still be validated by the system as untrusted input. The chat SHALL NOT ask for a structure.

#### Scenario: What is asked
- **WHEN** a generation is made
- **THEN** the call carries the fixed description of the structure, which names nothing of the person, subject, document or topic

#### Scenario: The provider does not respect the structure
- **WHEN** the answer is not a readable list of questions
- **THEN** the response is `502` and nothing is stored

#### Scenario: Chat
- **WHEN** a student asks in the chat
- **THEN** the call is made as before

### Requirement: An answer that repeats the instructions is refused
The system SHALL refuse the whole generation when the answer, inside or outside the list, repeats a sentence of the fixed instructions, ignoring letter case and spacing.

#### Scenario: Instructions copied into a question
- **WHEN** a field of a question holds a sentence of the fixed instructions
- **THEN** the response is `502` and nothing is stored

#### Scenario: Instructions copied before the list
- **WHEN** the answer copies the instructions and then gives questions
- **THEN** the response is `502` and nothing is stored

### Requirement: The order of the options does not depend on the model
Before storing a generated question the system SHALL put its four options in a random order and keep the correct one marked. Later edits SHALL keep the order the teacher sees.

#### Scenario: Shuffled draft
- **WHEN** the model marks an option as correct and the draft is stored
- **THEN** the same text is marked correct, wherever it was placed

#### Scenario: Editing
- **WHEN** the teacher saves an edit
- **THEN** the options stay in the order sent

### Requirement: A generation does not add a question the bank already holds
The system SHALL leave out a generated question whose text equals that of a question of the same document, or of another one in the same answer, ignoring letter case, accents, sentence punctuation and spacing. Signs that carry meaning in code or formulas SHALL count. The response SHALL report how many were left out for this reason, apart from the discarded ones.

#### Scenario: Already in the bank
- **WHEN** the model returns a question whose text the bank of the document holds, draft or published
- **THEN** it is not stored and the response counts it as a duplicate

#### Scenario: Everything is a duplicate
- **WHEN** every valid question is already in the bank
- **THEN** the response is `201` with no question and the number of duplicates

#### Scenario: Code is not punctuation
- **WHEN** two questions differ only in an operator, such as `i++` and `i--`
- **THEN** both are stored

#### Scenario: Another document
- **WHEN** the same text exists only in the bank of another document or subject
- **THEN** the question is stored
