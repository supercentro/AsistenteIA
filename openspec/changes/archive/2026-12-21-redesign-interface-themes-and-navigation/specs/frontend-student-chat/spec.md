# Spec Delta

## ADDED Requirements

### Requirement: Messages show their author and time
Each message SHALL show a decorative generic icon for its author beside the existing author label, and the time of the message as the server gave it (`created_at`), with the date when it is not today. A message the server has not returned yet SHALL show no time. No photo, name or other datum SHALL be added and no request SHALL change.

#### Scenario: Stored message
- **WHEN** the messages of a conversation are read
- **THEN** each shows the time of its `created_at` in the browser's time zone, also readable by assistive technology

#### Scenario: Message not yet confirmed
- **WHEN** a question is pending, or an answer is shown before the conversation is read again
- **THEN** no time is shown for it

## MODIFIED Requirements

### Requirement: Sources are shown as provided, without guarantees
Each assistant message SHALL give access to the sources the API associates with it: file name, page when there is one, and the snippet. Below 1280 px they are listed with their message, the snippet in an expandable detail. In the side panel the snippet of a cited source SHALL be visible; retrieved fragments stay apart and collapsed. From 1280 px they SHALL be shown in a side panel that shows one answer at a time: the latest answer with sources until the student chooses another, and the panel SHALL say which answer it shows. A source SHALL NOT be shown twice at once. The interface SHALL NOT state or imply that a source proves a statement, and SHALL show a neutral note that the information must be checked in the original document.

#### Scenario: Answer with sources
- **WHEN** an answer has sources
- **THEN** each source shows its file name and page (when not null) and its snippet shown as text, in the order given by the API

#### Scenario: Cited snippet in the panel
- **WHEN** the side panel shows an answer with cited sources
- **THEN** each snippet is readable without opening anything

#### Scenario: Choosing an answer on a wide screen
- **WHEN** the student chooses the sources of an earlier answer with the keyboard
- **THEN** the panel shows that answer's sources, keeps cited and retrieved ones apart, and the focus is not lost

#### Scenario: Answer without sources
- **WHEN** no answer of the conversation has sources
- **THEN** the panel shows no source and claims none

#### Scenario: Another conversation
- **WHEN** the student changes or deletes the conversation
- **THEN** the panel shows nothing of the previous one

#### Scenario: Source whose document was deleted
- **WHEN** a source has no chunk or document id
- **THEN** it is shown the same way, with its stored file name and page

#### Scenario: Neutral wording
- **WHEN** sources are shown
- **THEN** no text says that they support, prove or guarantee the answer, and a note says that the information must be checked in the original

#### Scenario: Sources are text
- **WHEN** a file name or snippet contains markup or direction characters
- **THEN** it is shown as text and never interpreted

### Requirement: The conversation is the centre of the chat page
The chat page SHALL give the thread and the question box the main space. From 1280 px a secondary column at the side MAY hold the source panel and the collapsed preferences control. Above the thread there SHALL be only the breadcrumb, the subject name, one compact notice with the policy link, the collapsed preferences control and, on narrow screens, the collapsed conversation control, except while the list is loading, empty or failed, when its heading, the new-conversation action and its state are shown there instead of the control. The list of conversations and the side column SHALL be secondary.

#### Scenario: Layout on a wide screen
- **WHEN** a student opens the chat on a wide screen
- **THEN** the thread and the box take the main column and the conversation list sits beside them as a secondary column

#### Scenario: Notice stays visible
- **WHEN** the chat page is shown
- **THEN** the test-version notice and the policy link are visible without opening anything

#### Scenario: Answers keep their evidence and states
- **WHEN** an answer has cited sources, has no material, or the request fails because the model or the search is unavailable
- **THEN** the cited markers and sources, the "no material" answer or the error with the question kept in the box are shown as the existing requirements say
