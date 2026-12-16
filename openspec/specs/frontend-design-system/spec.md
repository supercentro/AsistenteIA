# frontend-design-system Specification

## Purpose
Defines the visual tokens, shared base components and presentation rules that give the screens of the application one sober and consistent appearance.

The "redesigned screens" are login, registration, consent, privacy, the subject list, the chat and the frame around the signed-in screens.

## Requirements

### Requirement: Redesigned screens use shared tokens and base components
The redesigned screens SHALL take their colours, radii and control appearance from one set of named tokens and from the shared base components. The theme SHALL be light, with neutral surfaces, a single accent colour and the system font.

#### Scenario: No raw colours in redesigned screens
- **WHEN** the source of the redesigned screens and base components is checked automatically
- **THEN** none of them uses a palette colour directly instead of a named token

#### Scenario: Screens outside the redesign keep working
- **WHEN** a teacher, account or practice screen that uses a shared base component is used
- **THEN** its actions, messages and states work as before with the new appearance

### Requirement: One highlighted primary action
Each view or form of the redesigned screens SHALL highlight at most one action as primary. Other actions SHALL look secondary, and the control that confirms an irreversible deletion SHALL look destructive. A confirmation that deletes nothing, such as removing an enrolment or withdrawing the consent, SHALL NOT look destructive.

#### Scenario: Chat with preferences open
- **WHEN** a student opens the chat page and the preferences panel
- **THEN** sending the question is the only primary action of the page

#### Scenario: Confirmation that deletes nothing
- **WHEN** a user opens the confirmation to remove an enrolment or to withdraw the consent
- **THEN** the confirm control keeps the normal style it had before the redesign

#### Scenario: Deletion confirmation
- **WHEN** a student opens the confirmation to delete a conversation or the whole history
- **THEN** the confirm control looks destructive and the cancel control looks secondary

### Requirement: Accessible appearance
Text SHALL reach a contrast of 4.5:1 (3:1 for large text), control boundaries and focus indicators 3:1, every control SHALL show a visible focus and work with the keyboard, and buttons, fields, navigation items, standalone links and disclosure controls SHALL offer a target at least 44 px high. Links inside running text are excepted.

#### Scenario: Token contrast
- **WHEN** the foreground and background pairs of the tokens are checked
- **THEN** each pair meets its minimum ratio

#### Scenario: Touch targets
- **WHEN** a redesigned screen is rendered in a real browser
- **THEN** each of the listed controls is at least 44 px high

#### Scenario: Keyboard
- **WHEN** a user goes through a redesigned screen with the keyboard only
- **THEN** every control is reachable in reading order with a visible focus

### Requirement: No horizontal scrolling at the reference widths
The redesigned screens SHALL show their content without horizontal page scrolling or clipping at 320, 360, 768 and 1280 px.

#### Scenario: Reference widths with long content
- **WHEN** a redesigned screen with long unbroken names and texts is rendered at each width
- **THEN** the page has no horizontal scroll and no content is cut off

### Requirement: The signed-in frame shows where the user is
The navigation of the signed-in frame SHALL mark the current section visually and to assistive technology, and every redesigned screen SHALL have one level-one heading followed by lower levels in order.

#### Scenario: Current section
- **WHEN** a signed-in user is on the subject list or the account page
- **THEN** that navigation item is marked as current

#### Scenario: Items per role are unchanged
- **WHEN** a student, a teacher or an administrator is signed in
- **THEN** the navigation offers exactly the same destinations as before

### Requirement: The redesign keeps access rules, notices and states
The redesign SHALL NOT change routes, role restrictions, the consent gate, the requests sent, the text of notices about sources, deletion and data, or the loading, empty, error and success states. Answers and sources SHALL stay plain text and the token SHALL stay only in memory.

#### Scenario: Wrong role
- **WHEN** a teacher or an administrator opens a student's chat
- **THEN** the "not allowed" view is shown and no chat request is sent

#### Scenario: Missing consent
- **WHEN** a student without current consent opens a student screen
- **THEN** the consent screen holds them

#### Scenario: Subject of another student
- **WHEN** the API answers 403 or 404 for a subject
- **THEN** the subject is reported as not available and no earlier content of it is shown

#### Scenario: States
- **WHEN** a request of a redesigned screen is pending, returns nothing or fails
- **THEN** the loading, empty or error state with retry is shown as before
