# Spec Delta

## MODIFIED Requirements

### Requirement: Only the fragments and the count are sent to the model
A generation call SHALL carry fixed instructions, the selected fragments and the number of questions, and nothing that identifies a person, a subject, a document or a topic. No fragment SHALL be able to close or open the context block or to imitate the label of a fragment. A fragment that attempts neither SHALL be sent with its brackets, digits and symbols as stored.

#### Scenario: What reaches the model
- **WHEN** a generation is made
- **THEN** the call holds no name, address, identifier, subject name, file name or topic title

#### Scenario: A fragment that imitates the delimiters
- **WHEN** a fragment contains the closing tag of the context block, also in a compatibility or invisible-character form
- **THEN** it cannot close the block

#### Scenario: A fragment that imitates a label
- **WHEN** a fragment contains text in the form of a fragment label
- **THEN** it cannot be read as a label

#### Scenario: Code and formulas
- **WHEN** a fragment holds `a[4]`, `[1, 2]`, `x²` or `2ⁿ` and attempts no delimiter or label
- **THEN** the call holds those characters unchanged

## ADDED Requirements

### Requirement: An option that only refers to other options is refused
The system SHALL discard a generated item when one of its options consists only of a reference to other options, from a fixed list of Spanish and English forms, ignoring letter case, accents, spacing and final punctuation. An option that merely contains those words inside a longer statement SHALL be kept.

#### Scenario: All of the above
- **WHEN** an option of a generated item is "Todas las anteriores." or "None of the above"
- **THEN** the item is not stored and is counted as discarded

#### Scenario: A statement that uses the same words
- **WHEN** an option is "Elimina todas las filas anteriores a una fecha"
- **THEN** the item is kept

#### Scenario: The teacher's own edit
- **WHEN** the teacher edits a question and writes such an option
- **THEN** the edit is accepted

### Requirement: A generated item with a link is refused
The system SHALL discard a generated item when its question, an option or its explanation holds a link written with a scheme and `://`, with `www.` or with `mailto:`. It SHALL NOT rewrite the text.

#### Scenario: A planted link
- **WHEN** a generated explanation holds `http://notas.ejemplo.invalid`
- **THEN** the item is not stored and is counted as discarded

#### Scenario: Every item has one
- **WHEN** all the items of an answer are discarded
- **THEN** the response is `502` and nothing is stored

#### Scenario: A name with a dot
- **WHEN** a field holds `Node.js` or `main.py`
- **THEN** the item is kept

#### Scenario: The teacher's own edit
- **WHEN** the teacher adds a link while editing
- **THEN** the edit is accepted
