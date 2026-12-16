# frontend-explanation-preferences Specification

## Purpose
Shows a student, in the chat of each subject, how they asked to be explained and lets them change or remove it, saying what the choice does and does not do. Nothing is chosen for the student and nothing is inferred.

## Requirements

### Requirement: The panel exists only where the capability is switched on
The panel SHALL be rendered only when the build-time switch `VITE_STUDENT_PREFERENCES_ENABLED` is exactly `true` and the user is a student. The switch only hides the entry point and is not a security control: the backend setting decides.

#### Scenario: Switched off
- **WHEN** the switch is off, or the user is a teacher
- **THEN** the chat page shows no panel and the interface makes no request to the preferences routes

#### Scenario: Backend off, interface on
- **WHEN** the interface shows the panel and the API answers 404 to the read
- **THEN** the panel says the function is not available and never claims that anything was saved

### Requirement: The student sees, chooses, changes and removes the choices of the subject
The panel in the chat page of a subject SHALL load the stored choices, offer each of the two questions as a group of options with "no preference" as the default, save them with an explicit action, and remove them with another. It SHALL say that the choice is optional, that it only shapes the form of the answers of this subject, and that it can be changed or removed at any time.

#### Scenario: Nothing stored
- **WHEN** the student opens the panel and has no record
- **THEN** both groups show "no preference" and nothing has been sent

#### Scenario: Save
- **WHEN** the student chooses options and confirms
- **THEN** one write is sent, the panel shows the values of the answer and says they apply from the next question

#### Scenario: Remove
- **WHEN** the student removes their preferences of this subject
- **THEN** one delete is sent and the groups return to "no preference"

#### Scenario: Cancel
- **WHEN** the student leaves the panel without saving
- **THEN** no request is made

### Requirement: Every save is preceded by a visible notice
Next to the save action, every time and before the student confirms, the panel SHALL state what is stored (the two choices for this subject), that it is sent to Gemini as a style instruction with each question of this subject, who sees it (only the student), that it is removed if the student is unenrolled, and how to remove it.

#### Scenario: Notice shown
- **WHEN** the student is about to save
- **THEN** the notice is visible next to the save action and is part of the action's accessible description

#### Scenario: No notice, no save
- **WHEN** the notice cannot be shown
- **THEN** the save action is not offered

### Requirement: Failures never claim success
The panel SHALL show an error with a way to retry when a request fails, say that the result could not be confirmed on a 503 or no answer, hold the student at the consent screen on a 403 `CONSENT_REQUIRED`, end the session on a 401, treat a 404 of a save as "not enrolled in this subject", and never show the text the server sends.

#### Scenario: Server error
- **WHEN** a save is answered 500
- **THEN** an error is shown and the panel keeps showing the last stored values

#### Scenario: Outcome unknown
- **WHEN** a save is answered 503 or gets no answer in time
- **THEN** the panel says it could not confirm the result and offers to read the stored values again

#### Scenario: Consent not current
- **WHEN** a save is answered 403 `CONSENT_REQUIRED`
- **THEN** the consent gate holds the student again, as for the chat

#### Scenario: No longer enrolled
- **WHEN** a save is answered 404
- **THEN** the panel says the student is not enrolled in this subject and shows no stored value

### Requirement: The panel is accessible and writes nothing to the browser
The panel SHALL take every text from the Spanish copy module, work by keyboard with a visible focus indicator and without horizontal scrolling at 320 pixels, pass an accessibility scan without serious or critical violations, and write nothing to browser storage.

#### Scenario: Keyboard at 320 pixels
- **WHEN** the panel is used by keyboard at 320 pixels
- **THEN** every action can be completed without horizontal scrolling

#### Scenario: Nothing stored in the browser
- **WHEN** choices are saved and the page is reloaded
- **THEN** they come from the API and not from local storage, session storage or cookies

### Requirement: Existing conversations and the chat flow do not change
Saving or removing choices SHALL NOT alter any stored conversation or message, and a question SHALL be sent exactly as before: the interface does not send the choices with it.

#### Scenario: Question after a save
- **WHEN** a question is sent after saving choices
- **THEN** the request body is the same as without preferences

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
