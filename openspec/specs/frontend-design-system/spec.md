# frontend-design-system Specification

## Purpose
Defines the visual tokens, shared base components and presentation rules that give the screens of the application one sober and consistent appearance.

The "redesigned screens" are login, registration, consent, privacy, the subject list, the chat and the frame around the signed-in screens.

## Requirements

### Requirement: Redesigned screens use shared tokens and base components
Every screen of the application SHALL take its colours, radii and control appearance from one set of named tokens and from the shared base components. Both themes SHALL use neutral grey surfaces, a single turquoise accent and the system font. No font, icon or script SHALL be loaded from another origin.

#### Scenario: No raw colours in redesigned screens
- **WHEN** the source of the screens and components is checked automatically
- **THEN** none of them uses a palette colour directly instead of a named token

#### Scenario: Screens outside the redesign keep working
- **WHEN** a screen of any role is used after the redesign
- **THEN** its actions, messages and states work as before with the new appearance

### Requirement: One highlighted primary action
Each view or form of every screen SHALL highlight at most one action as primary. Other actions SHALL look secondary, and the control that confirms an irreversible deletion SHALL look destructive. A confirmation that deletes nothing, such as removing an enrolment or withdrawing the consent, SHALL NOT look destructive.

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
In both themes, text SHALL reach a contrast of 4.5:1 (3:1 for large text), control boundaries, focus indicators and graphical marks that carry information 3:1, and every control SHALL show a visible focus and work with the keyboard. Information SHALL NOT depend on colour alone, and every figure drawn as bars SHALL also be readable as a table or text.

#### Scenario: Target size
- **WHEN** a button, field, navigation item, standalone link or disclosure control is drawn
- **THEN** it offers a target at least 44 px high
- **AND** links inside running text are excepted

#### Scenario: Token contrast
- **WHEN** the foreground and background pairs of the tokens are checked in each theme
- **THEN** each pair meets its minimum ratio

#### Scenario: Touch targets
- **WHEN** a screen is rendered in a real browser
- **THEN** each of the listed controls is at least 44 px high

#### Scenario: Keyboard
- **WHEN** a user goes through a screen with the keyboard only
- **THEN** every control is reachable in reading order with a visible focus

### Requirement: No horizontal scrolling at the reference widths
Every screen SHALL show its content without horizontal page scrolling or clipping at 320, 360, 768, 1280, 1920 and 2560 px, in both themes.

#### Scenario: Reference widths with long content
- **WHEN** a screen with long unbroken names and texts is rendered at each width
- **THEN** the page has no horizontal scroll and no content is cut off

### Requirement: The signed-in frame shows where the user is
The navigation of the signed-in frame SHALL mark the current section visually and to assistive technology, and every screen SHALL have one level-one heading followed by lower levels in order.

#### Scenario: Current section
- **WHEN** a signed-in user is on a screen that has a navigation item
- **THEN** that item is marked as current

#### Scenario: Items per role are unchanged
- **WHEN** a student, a teacher or an administrator is signed in
- **THEN** the navigation offers only screens that role may open and whose interface switch is on

### Requirement: The redesign keeps access rules, notices and states
The redesign SHALL NOT change role restrictions, the consent gate, the requests sent to the API, the text of notices about sources, deletion and data, or the loading, empty, error and success states. It SHALL add one browser route, the teacher's materials screen, and keep every existing one. Answers and sources SHALL stay plain text and the token SHALL stay only in memory.

#### Scenario: Wrong role
- **WHEN** a teacher or an administrator opens a student's chat, or a student opens the materials screen
- **THEN** the "not allowed" view is shown and no request about it is sent

#### Scenario: Missing consent
- **WHEN** a student without current consent opens a student screen
- **THEN** the consent screen holds them

#### Scenario: Subject of another student
- **WHEN** the API answers 403 or 404 for a subject
- **THEN** the subject is reported as not available and no earlier content of it is shown

#### Scenario: States
- **WHEN** a request of a screen is pending, returns nothing or fails
- **THEN** the loading, empty or error state with retry is shown as before

### Requirement: Light and dark themes
Every screen SHALL be available in a light and a dark theme. A selector with three options, system, light and dark, SHALL be available with and without a session, SHALL have a visible or accessible label and SHALL show which option is selected. System SHALL be the default and SHALL follow the system preference.

#### Scenario: Follows the system
- **WHEN** a visitor without a stored choice has a dark system preference
- **THEN** the screens are shown in the dark theme and the selector shows system

#### Scenario: The system preference changes
- **WHEN** system is selected and the system preference changes while the application is open
- **THEN** the theme changes with it, without reloading

#### Scenario: Back to system
- **WHEN** a user who had chosen light or dark selects system
- **THEN** the system preference is followed again, also after reloading

#### Scenario: The user chooses
- **WHEN** the user selects light or dark with the keyboard or a pointer
- **THEN** the whole screen changes at once, without reloading and without losing what was typed

#### Scenario: The choice is remembered
- **WHEN** the user reloads the page after selecting light or dark
- **THEN** the chosen theme is shown from the first paint of the application, whatever the system preference says

### Requirement: Only the theme choice is stored
The interface SHALL store in the browser only an explicit light or dark choice, and SHALL remove it when the user selects system. It SHALL NOT store the token, the profile, texts, identifiers or anything about subjects or conversations.

#### Scenario: Stored content
- **WHEN** a user selects light or dark, signs in, uses the application and signs out
- **THEN** the browser storage holds only the theme choice

#### Scenario: System stores nothing
- **WHEN** the user never chooses, or selects system
- **THEN** the interface keeps no theme value in the browser storage

#### Scenario: Unusable storage or value
- **WHEN** the storage is not available or holds a value other than light or dark
- **THEN** the screens work and follow the system preference

### Requirement: The signed-in content uses the available width
The content of signed-in screens SHALL NOT have a fixed maximum width: it SHALL grow with the window, arranging blocks side by side where there is room. Running text and single forms MAY keep a reading measure inside their block.

#### Scenario: Wide screen
- **WHEN** a screen with several blocks is shown at 1920 or 2560 px
- **THEN** the content reaches both side paddings and no empty band is left beside a centred column

#### Scenario: Narrow screen
- **WHEN** the same screen is shown below 768 px
- **THEN** the blocks stack in reading order

### Requirement: Indicators are compact and adapt to the width
Each indicator SHALL be a card with a decorative icon, its label and its value, and the cards SHALL take as many columns as the width allows. No figure SHALL be added, derived or removed.

#### Scenario: Same figures at any width
- **WHEN** a screen with indicators is shown at a narrow and at a wide width
- **THEN** the same labels and values are shown, in the same order, in more or fewer columns

### Requirement: Column charts have an equivalent table
The weekly questions and the daily calls and failures SHALL be drawn as columns from 768 px, with each value written and an unknown value left as a labelled gap. The columns SHALL be hidden from assistive technology and a table with the same values SHALL be present; below 768 px that table SHALL be visible. Periods that do not fit SHALL NOT be squeezed: the chart SHALL scroll inside its panel, without page scroll, and the scrolling area SHALL then be reachable by keyboard.

#### Scenario: Same values
- **WHEN** the columns are drawn
- **THEN** the table holds the same periods and values

#### Scenario: Withheld or unknown value
- **WHEN** a period has no value
- **THEN** it has no column and no zero, and reads with the existing unknown or insufficient-data text
