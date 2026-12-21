# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

### Requirement: Authenticated layout with role navigation
A signed-in user SHALL see a layout with the application name, a navigation that depends on the role from the profile, the user's name, the theme control and a sign-out control. A student and a teacher SHALL always have the subject list and the account page; a student SHALL also have the practice overview while its switch is on. Inside a subject, a student SHALL additionally have its chat, practice and saved history, and a teacher its subject page, material, activity, topics, signals and suggestions, each only while its interface switch is on. An `admin` SHALL NOT have the subject list or the account page and SHALL have the usage screen only while its setting is on. Items for features that do not exist SHALL NOT be shown.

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
- **THEN** the navigation offers the usage screen and sign-out only

#### Scenario: Usage link for another role or with the setting off
- **WHEN** a student or a teacher is signed in, or the interface setting is off
- **THEN** no link to the usage screen is shown
