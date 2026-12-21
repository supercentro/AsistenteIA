# frontend-student-chat Specification

## Purpose
Lets a student ask questions about the material of a subject they are enrolled in, read the answers with the fragments the backend associates with them, continue earlier conversations and delete their conversations, using the existing API and leaving every authorization decision to the backend.

## Requirements

### Requirement: A student opens the chat of an enrolled subject
The interface SHALL provide `/subjects/{subject_id}/chat` for students, reached from a link on each card of the student's subject list. Teachers and visitors without a student session SHALL NOT see it, and a student who has lost access SHALL be told so.

#### Scenario: Student opens the chat
- **WHEN** an enrolled student opens the page
- **THEN** it shows the subject name, the conversations of the subject (on a narrow screen, behind a collapsed control when there are any), the message box and the notice that this is a test version, with loading, empty and error states

#### Scenario: Teacher opens the route
- **WHEN** a teacher opens the page
- **THEN** the forbidden screen is shown and no chat or conversation request is sent

#### Scenario: Anonymous visitor
- **WHEN** a visitor without a session opens the page
- **THEN** the interface redirects to login and, after a student signs in, returns to the page

#### Scenario: Student without current consent
- **WHEN** a student whose consent is missing or outdated opens the page
- **THEN** the consent screen holds them first, as for any student route

#### Scenario: Not enrolled or subject gone
- **WHEN** the API answers 403 or 404 to the subject's data or to a question
- **THEN** the page says that the subject is not available to this account, with a link back to the list, and no stale conversation is shown

#### Scenario: Link from the list
- **WHEN** a student sees the subject list
- **THEN** each subject has a link to its chat, and a teacher's list has none

### Requirement: A student asks a question and reads a plain-text answer
The message box SHALL accept 1 to 2000 characters, send `POST /chat` with the subject and, when a conversation is open, its id, and show the answer as plain text. While the request is pending the send control SHALL be disabled and a polite status SHALL say that the assistant is answering. A "no material" answer SHALL appear as an ordinary assistant message.

#### Scenario: Question answered
- **WHEN** the student sends a valid question
- **THEN** the question appears at once, the answer appears below it when it arrives, the box is cleared and keeps the focus, and the conversation is open for the next question

#### Scenario: Invalid question
- **WHEN** the box is empty, only blanks or over 2000 characters
- **THEN** no request is sent, the box receives focus and the error is linked to it

#### Scenario: Answer without material
- **WHEN** the API answers with `no_material` and no sources
- **THEN** the answer text is shown as a normal assistant message with no sources list

#### Scenario: Text is plain
- **WHEN** a question or an answer contains markup, Markdown, long unbroken text or line breaks
- **THEN** it is shown literally, wraps without horizontal scrolling and keeps its line breaks

#### Scenario: Double submission
- **WHEN** a question is pending
- **THEN** the send control is disabled so the same question is not sent twice

#### Scenario: The open conversation does not change while a question is pending
- **WHEN** a question is pending
- **THEN** the conversation list, the new-conversation action and every confirm control are disabled, and the answer appears in the conversation the question was asked in, which stays selected

#### Scenario: New messages are announced
- **WHEN** an answer arrives
- **THEN** it is announced politely to assistive technology

### Requirement: Sources are shown as provided, without guarantees
Each assistant message SHALL give access to the sources the API associates with it: file name, page when there is one, and the snippet. A source SHALL NOT be shown twice at once. The interface SHALL NOT state or imply that a source proves a statement, and SHALL show a neutral note that the information must be checked in the original document.

#### Scenario: Sources below 1280 px
- **WHEN** the screen is narrower than 1280 px
- **THEN** the sources are listed with their message, the snippet in an expandable detail

#### Scenario: Sources from 1280 px
- **WHEN** the screen is 1280 px wide or more
- **THEN** the sources are shown in a side panel for one answer at a time: the latest answer with sources until the student chooses another
- **AND** the panel says which answer it shows
- **AND** the snippet of a cited source is visible there, while retrieved fragments stay apart and collapsed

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

### Requirement: The student reads and continues the conversations of the subject
The page SHALL list the student's conversations of that subject, newest first, each labelled by the preview given by the API or, when the API gives none, by its date and time, SHALL open one to show its messages with their sources in order, and SHALL let the student continue it or start a new one.

#### Scenario: List of conversations
- **WHEN** the student has conversations in the subject
- **THEN** they are listed newest first by preview, only those of this subject, and none of another student

#### Scenario: Conversation without a preview
- **WHEN** the API gives a conversation no preview (`last_message_preview` null)
- **THEN** it is labelled with its date and time, so several conversations stay distinguishable

#### Scenario: Open a conversation
- **WHEN** the student opens a conversation
- **THEN** its messages appear in order, answers with their sources, and the next question continues that conversation

#### Scenario: New conversation
- **WHEN** the student starts a new conversation
- **THEN** the thread is empty and the next question sends no conversation id

#### Scenario: No conversations
- **WHEN** the subject has none
- **THEN** an empty state invites the student to ask the first question

#### Scenario: Conversation no longer available
- **WHEN** the API answers 404 to the messages of a conversation
- **THEN** the thread says that the conversation is not available and the list is refreshed

#### Scenario: Older answers do not undo a change
- **WHEN** a list or messages request that started before a question, an answer or a deletion answers after it
- **THEN** the new message is still shown and the deleted conversation does not come back

### Requirement: A student deletes one conversation after confirmation
Each conversation SHALL offer a delete action that asks for an inline confirmation stating that the conversation and its messages are permanently deleted, and only then calls `DELETE /conversations/{id}`.

#### Scenario: Confirmed deletion
- **WHEN** the student confirms
- **THEN** the conversation leaves the list, and if it was open the thread returns to the empty state

#### Scenario: Cancelled deletion
- **WHEN** the student cancels
- **THEN** no request is sent and the focus returns to the delete action

#### Scenario: Already gone or failed
- **WHEN** the API answers 404 the conversation is removed with a notice; when it answers 5xx or does not answer it stays with an error and the student can try again

#### Scenario: Deletion in flight
- **WHEN** a deletion is pending
- **THEN** every confirm control is disabled

### Requirement: A student deletes the whole history after confirmation
The student's subject list SHALL offer a "delete my whole history" action with an inline confirmation stating that it permanently deletes every conversation of the account in every subject, including subjects the student no longer sees, and does not delete the account. Only then SHALL it call `DELETE /users/me/conversations`.

#### Scenario: Confirmed deletion
- **WHEN** the student confirms
- **THEN** the request is sent, every conversation list is emptied and a notice says the history was deleted

#### Scenario: Cancelled or failed
- **WHEN** the student cancels, nothing is sent; when the request fails the history stays and an error is shown

#### Scenario: Teacher
- **WHEN** a teacher opens the subject list
- **THEN** no such action is present

### Requirement: Limits and failures are explained and never lose the question
Every documented failure of `POST /chat` SHALL have its own Spanish message, chosen by status and code, and the typed question SHALL stay in the box. The client limit for a question SHALL be longer than the model's limit.

#### Scenario: Rate limit
- **WHEN** the API answers 429
- **THEN** the message says to wait the seconds given by `Retry-After` when present and that the limit may be shared by users of the same connection

#### Scenario: Provider unavailable
- **WHEN** the API answers 502 `LLM_UNAVAILABLE`
- **THEN** the message says that the assistant is not available and to try again, and the question stays in the box

#### Scenario: Answer blocked
- **WHEN** the API answers 502 `LLM_BLOCKED`
- **THEN** the message says that the answer could not be given and to rephrase, and the question stays in the box

#### Scenario: The conversation is gone
- **WHEN** the API answers 404 to a question that carried a conversation id
- **THEN** the page says that the conversation is not available, keeps the subject, the list (refreshed) and the question in the box, and the next question starts a new conversation

#### Scenario: Server or network failure
- **WHEN** the API answers 5xx, 422 or does not answer
- **THEN** a Spanish error is shown, the question stays in the box and nothing is added to the thread

#### Scenario: Timeout
- **WHEN** a question exceeds the client limit
- **THEN** the message says that the answer may have been saved, the conversation and the list are requested again, and the student reviews them before asking again

#### Scenario: Consent changed
- **WHEN** the API answers 403 `CONSENT_REQUIRED`
- **THEN** the student is held at the consent screen by the existing gate and the question is not sent again by the interface

#### Scenario: Session expired
- **WHEN** the API answers 401
- **THEN** the session ends as for any other request and no error is flashed

### Requirement: The chat follows the shared UI and privacy rules
Every new screen and message SHALL use the single Spanish copy module, accessible and keyboard-operable controls, no horizontal scrolling at 320 px, and the shared loading, empty and error states. The chat page SHALL show a notice that this is a test version, that questions and fragments go to Gemini (Google) and that only fictitious data must be used, with a link to the privacy draft that does not end the session. No token, question, answer or server message SHALL be logged.

#### Scenario: Copy and accessibility
- **WHEN** the copy check and the automated accessibility scan run on the chat page in each state
- **THEN** no user-facing string is inline and no serious violation is reported

#### Scenario: Notice and policy link
- **WHEN** the chat page is shown
- **THEN** the notice is visible and its link to the policy opens in a new tab without ending the session

#### Scenario: Nothing sensitive in diagnostics
- **WHEN** a question fails
- **THEN** diagnostics contain only method, path without query, and status

### Requirement: The arrival of an answer does not take the focus from another control

After an answer arrives, the question box SHALL receive the focus only when the focus is on the question form or has fallen to the page body. A control the student moved to, such as the confirmation of a deletion or a conversation button, SHALL keep the focus.

#### Scenario: The focus returns to the box after a normal answer
- **WHEN** the student sends a question and the focus is on the form or the send button, which becomes disabled while the answer is pending
- **THEN** the box receives the focus when the answer arrives

#### Scenario: An open confirmation keeps the focus
- **WHEN** the student opens the delete confirmation of a conversation while an answer is pending and the answer arrives
- **THEN** the confirmation group keeps the focus, the answer is shown, and the confirm control stays disabled until the answer has arrived

#### Scenario: A conversation button keeps the focus
- **WHEN** the focus is on another control of the page when the answer arrives
- **THEN** that control keeps the focus

### Requirement: Cited sources show their marker and retrieved fragments are shown apart
Sources cited by the answer (`attribution` cited) SHALL be shown under a label that says material cited in the answer, each with its marker number. Sources that were only retrieved (`attribution` retrieved, absent or null) SHALL be shown apart, collapsed, under a label that says the answer does not indicate which fragments it used, without marker numbers.

#### Scenario: Answer with cited sources
- **WHEN** an answer has sources with `attribution` cited
- **THEN** each source shows its marker number, in the order given by the API, under the label of material cited in the answer

#### Scenario: Answer with retrieved fragments only
- **WHEN** an answer has sources with `attribution` retrieved
- **THEN** they are inside a collapsed detail whose label says that the answer does not indicate which fragments it used, each with file name, page and snippet but no marker number

#### Scenario: Answer from an older server without the field
- **WHEN** the API gives sources and no `attribution`
- **THEN** they are shown as retrieved material, without marker numbers

### Requirement: The conversation is the centre of the chat page
The chat page SHALL give the thread and the question box the main space. From 1280 px a secondary column at the side MAY hold the source panel and the collapsed preferences control. The list of conversations and the side column SHALL be secondary.

#### Scenario: What sits above the thread
- **WHEN** the chat page is drawn
- **THEN** above the thread there is only the breadcrumb, the subject name, one compact notice with the policy link, the collapsed preferences control and, on narrow screens, the collapsed conversation control
- **AND** while the list is loading, empty or failed, its heading, the new-conversation action and its state are shown there instead of the control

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

### Requirement: Messages show their author and time
Each message SHALL show a decorative generic icon for its author beside the existing author label, and the time of the message as the server gave it (`created_at`), with the date when it is not today. A message the server has not returned yet SHALL show no time. No photo, name or other datum SHALL be added and no request SHALL change.

#### Scenario: Stored message
- **WHEN** the messages of a conversation are read
- **THEN** each shows the time of its `created_at` in the browser's time zone, also readable by assistive technology

#### Scenario: Message not yet confirmed
- **WHEN** a question is pending, or an answer is shown before the conversation is read again
- **THEN** no time is shown for it
