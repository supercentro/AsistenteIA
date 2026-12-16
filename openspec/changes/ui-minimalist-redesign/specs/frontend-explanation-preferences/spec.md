# Spec Delta

## ADDED Requirements

### Requirement: The panel is collapsed until the student opens it
Where the panel exists, it SHALL appear on the chat page as a collapsed control named after it. Opening it SHALL show the choices, the notice that precedes saving, and the actions and messages of the panel.

#### Scenario: Collapsed on arrival
- **WHEN** a student opens the chat page
- **THEN** only the named control is visible and nothing is saved or changed

#### Scenario: Something to report while collapsed
- **WHEN** the first read of the preferences fails, or a save or removal ends, while the panel is collapsed
- **THEN** the panel opens and shows the message

#### Scenario: Notice before saving
- **WHEN** the student opens the panel
- **THEN** the save action is visible together with its notice

#### Scenario: Switched off or another role
- **WHEN** the interface setting is off or the user is not a student
- **THEN** no control and no panel exist

#### Scenario: Not enrolled
- **WHEN** saving the preferences answers 404
- **THEN** the panel says that the student is not enrolled in the subject

#### Scenario: Not available
- **WHEN** reading the preferences answers 404
- **THEN** the panel opens by itself and says that the function is not available
