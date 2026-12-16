# Spec Delta

## ADDED Requirements

### Requirement: The conversation is the centre of the chat page
The chat page SHALL give the thread and the question box the main space. Above them there SHALL be only the way back, the subject name, one compact notice with the policy link, the collapsed preferences control and, on narrow screens, the collapsed conversation control. The list of conversations SHALL be secondary.

#### Scenario: Layout on a wide screen
- **WHEN** a student opens the chat on a wide screen
- **THEN** the thread and the box take the main column and the conversation list sits beside them as a secondary column

#### Scenario: Notice stays visible
- **WHEN** the chat page is shown
- **THEN** the test-version notice and the policy link are visible without opening anything

#### Scenario: Answers keep their evidence and states
- **WHEN** an answer has cited sources, has no material, or the request fails because the model or the search is unavailable
- **THEN** the cited markers and sources, the "no material" answer or the error with the question kept in the box are shown as the existing requirements say

### Requirement: The conversation list collapses on narrow screens
Below 768 px, when there are conversations, the list and the new-conversation action SHALL be hidden behind a control that says whether they are expanded. Choosing a conversation or starting a new one SHALL collapse them again. From 768 px they SHALL be always visible and the control SHALL NOT be shown.

#### Scenario: Loading, empty or failed list
- **WHEN** the list is loading, has no conversation or could not be loaded, on a narrow screen
- **THEN** its state, with retry after a failure, is visible without opening anything and no control to collapse it is shown

#### Scenario: A deletion fails while the list is collapsed
- **WHEN** the student collapses the list while a deletion is pending and it fails or the conversation was already gone
- **THEN** the list is expanded with the message

#### Scenario: Open and choose
- **WHEN** a student on a narrow screen opens the control and chooses a conversation
- **THEN** its messages are shown and the list collapses

#### Scenario: Keyboard and assistive technology
- **WHEN** the control is focused and activated with the keyboard
- **THEN** it announces whether the list is expanded and the focus is not lost

#### Scenario: Question pending
- **WHEN** a question is pending and the list is expanded
- **THEN** the conversations and the confirm controls stay disabled
