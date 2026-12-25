# frontend-app-shell Specification

## Purpose
Defines the authenticated application frame, the shared loading, error and empty states, and the read-only subject list, together with the accessibility, responsive and copy rules every screen follows, so that later changes add screens on a common, tested base.

## Requirements

### Requirement: Authenticated layout with role navigation
A signed-in user SHALL see a layout with the application name, a navigation that depends on the role from the profile, the user's name, the theme control and a sign-out control. Items for features that do not exist SHALL NOT be shown.

#### Scenario: Items by role
- **WHEN** a student or a teacher is signed in
- **THEN** the navigation always has the subject list and the account page
- **AND** a student also has the practice overview while its switch is on

#### Scenario: Items inside a subject
- **WHEN** a user is inside a subject
- **THEN** a student additionally has its chat, practice and saved history
- **AND** a teacher its subject page, material, activity, topics, signals and suggestions, each only while its interface switch is on

#### Scenario: Administrator items
- **WHEN** an `admin` is signed in
- **THEN** the subject list and the account page are not offered
- **AND** the usage screen and the quality screen are each offered only while their own setting is on, under the heading «Administración»

#### Scenario: Student navigation
- **WHEN** a student is on the subject list, outside any subject
- **THEN** the navigation offers the subject list, the account page, the practice overview when it is on, and no subject link

#### Scenario: Student inside a subject
- **WHEN** a student opens a screen of one subject
- **THEN** the navigation also offers the screens of that subject that are on

#### Scenario: Teacher navigation
- **WHEN** a teacher is signed in and outside any subject
- **THEN** the navigation offers the subject list, the account page and sign-out, with copy that matches a teacher

#### Scenario: Teacher inside a subject
- **WHEN** a teacher opens a screen of one of their subjects
- **THEN** the navigation offers its subject page, material and the enabled analysis screens, and no student screen

#### Scenario: Switch off
- **WHEN** the interface switch of a screen is off
- **THEN** no link to it is shown and opening its route behaves as before

#### Scenario: Unknown routes
- **WHEN** any visitor opens a route that does not exist
- **THEN** the Spanish not-found view is shown with a link back to the start

#### Scenario: Administrator
- **WHEN** an administrator signs in
- **THEN** an administrator home is shown with sign-out, and no subject, conversation or consent data is requested

#### Scenario: Administrator opens a course route
- **WHEN** an administrator opens a route of students or teachers
- **THEN** the "not allowed" view is shown and its data is not requested

#### Scenario: Administrator with the usage dashboard on
- **WHEN** an administrator is signed in and the interface setting is on
- **THEN** the navigation offers the usage screen, the quality screen if its setting is also on, and sign-out, and no other destination

#### Scenario: Usage link for another role or with the setting off
- **WHEN** a student or a teacher is signed in, or the interface setting is off
- **THEN** no link to the usage screen is shown

#### Scenario: Quality link for another role or with the setting off
- **WHEN** a student or a teacher is signed in, or the quality setting of the interface is off
- **THEN** no link to the quality screen is shown, and an administrator opening its route sees the not-found view

### Requirement: Read-only subject list
The interface SHALL show the subjects returned by `GET /subjects` to students and teachers in the order received, with name and description, plus the role-specific entry points described in the scenarios below (capabilities `frontend-student-chat` and `frontend-teacher-materials`). It SHALL NOT offer control to edit or delete a subject from the list.

#### Scenario: Subjects are shown
- **WHEN** the API returns subjects
- **THEN** each subject appears with its name and, when present, its description

#### Scenario: Student sees only the API result
- **WHEN** a student opens the list
- **THEN** exactly the subjects returned by the API are shown and nothing else is derived or fetched for other subjects

#### Scenario: Teacher sees only the API result
- **WHEN** a teacher opens the list
- **THEN** exactly the subjects returned by the API are shown

#### Scenario: Text is rendered as text
- **WHEN** a name or description contains markup, long unbroken text or line breaks
- **THEN** the markup is shown literally, long text wraps inside its container without horizontal scrolling, and line breaks are preserved in the description

#### Scenario: No management controls
- **WHEN** the list is shown to a student
- **THEN** no create, edit or enrollment control is present and the only subject links lead to the chat of that subject, and for a teacher no delete, edit or enrollment control is present

#### Scenario: Student entry points
- **WHEN** the list is shown to a student
- **THEN** each card has a link to the chat of that subject and the list has the action to delete the whole history

#### Scenario: Teacher sees the create form and the links only
- **WHEN** the list is shown to a teacher
- **THEN** the create-subject form and a link to each subject page are present, and no delete, edit or enrollment control is present

#### Scenario: Student sees the chat links and the history action
- **WHEN** the list is shown to a student
- **THEN** each subject has a link to its chat and the list offers the delete-history action

### Requirement: Shared loading, error and empty states
Every data-driven view SHALL show a loading state while waiting, an error state with a retry control when the request fails, and an empty state when there is nothing to show.

#### Scenario: Loading
- **WHEN** the subject request is in flight
- **THEN** a loading indicator with a polite status announcement is shown and no empty or error state appears

#### Scenario: Empty list
- **WHEN** the API returns an empty list
- **THEN** a Spanish empty message appropriate to the role is shown

#### Scenario: Failure and retry
- **WHEN** the request fails
- **THEN** a Spanish error is announced to assistive technology with a retry control, and activating it sends the request again

#### Scenario: Session expires while loading
- **WHEN** the request is answered with 401
- **THEN** the error state is not shown and the login flow of session expiry takes over

### Requirement: All user-facing text comes from one Spanish module
Every string shown to the user, including labels, buttons, notices, error messages and accessible names, SHALL come from the single Spanish copy module and not be written inline in components.

#### Scenario: No inline copy
- **WHEN** the components and pages are inspected by an automated check
- **THEN** no user-visible Spanish literal is found outside the copy module

### Requirement: Accessible forms and screens
Every input SHALL have a visible label, validation errors SHALL be tied to their fields and announced, a failed submit SHALL move focus to the first invalid field, everything SHALL be operable with the keyboard with a visible focus indicator, and each screen SHALL have a single level-one heading.

#### Scenario: Labels and errors
- **WHEN** a form is shown and then submitted with invalid values
- **THEN** each input has an accessible name, each error is associated with its input and announced, and focus moves to the first invalid field

#### Scenario: Keyboard use
- **WHEN** a user completes login, registration and sign-out with the keyboard only
- **THEN** every step is reachable and activatable in a logical order

#### Scenario: Automated accessibility check
- **WHEN** an automated accessibility scan runs on the login, registration, subject list and not-found screens
- **THEN** it reports no serious or critical violations

### Requirement: Responsive layout
The screens SHALL be usable from a 320 px wide viewport up to desktop widths without horizontal page scrolling.

#### Scenario: Narrow viewport
- **WHEN** a screen is rendered at 320 px width
- **THEN** the form controls, navigation and subject cards fit the viewport and no horizontal scrollbar appears on the page

### Requirement: Loading of screens is split by route
Authentication screens and the authenticated area SHALL be loaded on demand so that a visitor does not download code for screens they cannot open.

#### Scenario: Lazy loading
- **WHEN** the production build is inspected
- **THEN** the login, registration and authenticated screens are emitted as separate chunks

### Requirement: Collapsible side navigation
From 768 px the navigation SHALL be a side column that the user can collapse and expand; collapsed, every destination SHALL keep its accessible name. Below 768 px it SHALL be hidden behind a menu control that says whether it is expanded, closes on choosing a destination or pressing Escape, and returns the focus to the control.

#### Scenario: Collapse on a wide screen
- **WHEN** the user collapses the navigation with the keyboard
- **THEN** the content takes the space, the control announces the state and each destination keeps its name

#### Scenario: Menu on a narrow screen
- **WHEN** the user opens the menu and presses Escape
- **THEN** it closes and the focus returns to the menu control

#### Scenario: No extra requests
- **WHEN** the navigation is shown on any screen
- **THEN** it sends no API request of its own

### Requirement: The navigation names the current subject
Inside a subject, the group of subject links SHALL be headed by the subject's name when the application already holds it for the signed-in user, and by a generic label otherwise. The navigation SHALL NOT send any request to obtain it.

#### Scenario: Name already loaded
- **WHEN** a user opens a subject after its name was loaded in this session
- **THEN** the subject links are headed by that name, shown as plain text and wrapping without horizontal scrolling

#### Scenario: Name not loaded
- **WHEN** a screen of a subject is opened and no name is held yet
- **THEN** the generic label is shown, no request is added, and the name appears if the screen itself loads it

#### Scenario: Subject not available or not allowed
- **WHEN** the screen reports the subject as not available or not allowed, even if its name was loaded before
- **THEN** the navigation does not show the name

#### Scenario: Another subject or another user
- **WHEN** the user moves to another subject, or signs out and another user signs in
- **THEN** no name of the previous subject or user is shown

### Requirement: Screens below the subject list show the way to them
A signed-in screen below the subject list SHALL show a breadcrumb in its header, with links to the levels above, in place of a separate back link. The subject level SHALL follow the naming rules of the navigation and SHALL NOT cause a request.

#### Scenario: Screen of a subject
- **WHEN** a user opens a screen inside a subject
- **THEN** the breadcrumb links to the subject list and, for a screen below the subject's first one, to that screen, and marks the current level

#### Scenario: Subject not available or not allowed
- **WHEN** the subject is reported as not available or not allowed
- **THEN** no subject name is shown and the link to the list remains
