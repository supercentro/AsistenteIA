## MODIFIED Requirements

### Requirement: Authenticated layout with role navigation
A signed-in user SHALL see a layout with the application name, a navigation that depends on the role from the profile, the user's name and a sign-out control. The navigation of a student and of a teacher SHALL include the account page; that of an `admin` SHALL NOT include the subject list or the account page. Navigation items for features that do not exist yet SHALL NOT be shown.

#### Scenario: Student navigation
- **WHEN** a student is signed in
- **THEN** the navigation offers the subject list, the account page and sign-out only

#### Scenario: Teacher navigation
- **WHEN** a teacher is signed in
- **THEN** the navigation offers the subject list, the account page and sign-out only, with copy that matches a teacher

#### Scenario: Unknown routes
- **WHEN** any visitor opens a route that does not exist
- **THEN** the Spanish not-found view is shown with a link back to the start

#### Scenario: Administrator
- **WHEN** an administrator signs in
- **THEN** an administrator home is shown with sign-out, and no subject, conversation or consent data is requested

#### Scenario: Administrator opens a course route
- **WHEN** an administrator opens a route of students or teachers
- **THEN** the "not allowed" view is shown and its data is not requested
