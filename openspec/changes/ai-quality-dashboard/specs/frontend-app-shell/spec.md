# Spec Delta

## MODIFIED Requirements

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
