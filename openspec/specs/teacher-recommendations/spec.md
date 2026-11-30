# teacher-recommendations Specification

## Purpose
Lets the teacher who owns a subject see optional suggestions about topics of its material, each with the aggregate evidence it rests on, as something to judge and never as a finding or an instruction.

## Requirements

### Requirement: Only the owning teacher sees recommendations
The view SHALL show recommendations only from data the backend gave to the signed-in teacher for that subject through the topic ranking and the topics worth reviewing. It SHALL NOT widen who can read either.

#### Scenario: The owner
- **WHEN** the owning teacher opens the view with every switch on
- **THEN** recommendations of that subject only are shown

#### Scenario: Another teacher
- **WHEN** a teacher who does not own the subject opens its address
- **THEN** the view shows the same "not available" state as for an unknown subject and no recommendation

#### Scenario: Student
- **WHEN** a student opens the address
- **THEN** the forbidden page is shown and neither source is requested

#### Scenario: No session
- **WHEN** a caller without a session opens the address
- **THEN** they are sent to sign in and neither source is requested

#### Scenario: Another subject right after
- **WHEN** a teacher moves from one subject's view to another's
- **THEN** nothing of the first subject is shown for the second

### Requirement: The view is switched off by default
The view SHALL exist only when its own switch and the three switches it builds on are exactly on. Its own switch SHALL be off by default. The backend switches SHALL keep deciding whether any figure is returned.

#### Scenario: Own switch off
- **WHEN** the recommendations switch is not on
- **THEN** there is no link and no page, no request is sent and the other views are as before

#### Scenario: A source switched off in the backend
- **WHEN** either source answers that it is not available
- **THEN** the view shows the "not available" state and no recommendation from the other source

### Requirement: Only the two existing reads are used
Opening the view SHALL send one read of the topic ranking and one of the topics worth reviewing, with no parameter, and no other request about students, messages or recommendations. It SHALL NOT poll, write anything, keep either response after leaving, or use browser storage.

#### Scenario: One visit
- **WHEN** the owner loads the view
- **THEN** each source is requested once and no request changes data

#### Scenario: Leaving and returning
- **WHEN** the owner leaves the view and opens it again
- **THEN** both sources are read again

### Requirement: Both sources must describe the same window
Recommendations SHALL be shown only when both responses were received and state the same window, the same number of defined topics, the same documents without topics, the same restarted documents with their week, and the same data for every topic present in both. Otherwise the view SHALL show none and offer to read both again.

#### Scenario: Windows differ
- **WHEN** one response covers other weeks than the other
- **THEN** no recommendation is shown, the view says why and offers to retry

#### Scenario: Material changed between the reads
- **WHEN** only one response lists a document as restarted or without topics, or a topic of both differs
- **THEN** no recommendation is shown, the view says why and offers to retry

#### Scenario: One read fails
- **WHEN** one source answers and the other fails
- **THEN** no recommendation is shown and retrying reads both

#### Scenario: Expired session
- **WHEN** a read is refused because the session ended
- **THEN** the usual sign-in flow follows and no recommendation is shown

### Requirement: Deepening rests only on frequency of consultation
For each topic of the ranking the view SHALL suggest that the teacher could deepen it, showing the number of answers that cited it, its document, its pages and the date it is counted from. This section SHALL NOT depend on the other source and SHALL say that frequency is interest, not difficulty.

#### Scenario: A ranked topic
- **WHEN** the ranking holds a topic with 20 answers
- **THEN** a suggestion to deepen it shows that figure, its document and its pages

#### Scenario: Also listed as worth reviewing
- **WHEN** the same topic is also in the other source
- **THEN** the suggestion to deepen it is exactly the one shown when it is not

#### Scenario: Not ranked
- **WHEN** a topic is not in the ranking
- **THEN** nothing is said about how often it was consulted

### Requirement: Reinforcing rests only on possible difficulty
For each topic of the topics worth reviewing the view SHALL suggest checking it with the class and reinforcing it if needed, showing how many students asked about it and how many used a phrase of not understanding, of not being able to solve something or of asking for another explanation, its document, its pages and the date it is counted from. This section SHALL NOT depend on the ranking and SHALL NOT say that students did not understand.

#### Scenario: A listed topic
- **WHEN** a topic has 13 students asking and 6 with a signal
- **THEN** a suggestion to check and reinforce it shows both figures, its document and its pages

#### Scenario: Wording
- **WHEN** the texts of the view are scanned
- **THEN** none says that a topic is difficult, was not understood or was learned

### Requirement: The reinforce section says how it was counted
The section SHALL say that its figures come from a fixed list of expressions, that they can miss students and include students who meant something else or already solved their doubt, and that it is not evidence of not having understood, and SHALL link to the view of topics worth reviewing, where the rule is written in full.

#### Scenario: Reading the evidence
- **WHEN** the reinforce section is shown, with or without suggestions
- **THEN** those statements and the link are on screen

### Requirement: Absence is never evidence
The view SHALL NOT derive any suggestion or statement about a topic from its being missing in either source. It SHALL say that not seeing a topic in a list does not mean it was understood, that the deepen list holds at most five topics, and that a topic is listed for reinforcement only with enough students who used those phrases and enough who did not, so it may be missing with few students or when almost all used them.

#### Scenario: Frequent topic without a listed signal
- **WHEN** a ranked topic is not among the topics worth reviewing
- **THEN** no text says or implies that it has no difficulty

#### Scenario: Nothing to reinforce
- **WHEN** the topics worth reviewing are empty
- **THEN** the section says there is not enough to show and that this does not mean there is nothing to review

### Requirement: Practice is proposed with the basis of its suggestion
Each suggestion SHALL include an optional idea of practice on the pages of the topic, stating whether it comes from frequency of consultation or from a possible difficulty. It SHALL be a fixed text: no exercise is generated.

#### Scenario: Topic in both sources
- **WHEN** a topic is in both
- **THEN** each of its two suggestions carries its own idea of practice and its own basis, and they are not merged

### Requirement: No score and no priority
The view SHALL show the two kinds of suggestion in separate sections, each ordered by document and first page. It SHALL NOT number, score, grade, colour by amount or order suggestions by any figure, and SHALL NOT combine the two figures of a topic.

#### Scenario: Higher figure
- **WHEN** a later page has a higher figure than an earlier one
- **THEN** the earlier page is still listed first

### Requirement: The teacher decides
The view SHALL say that these are optional ideas that the teacher judges. It SHALL offer no way to accept, rate, dismiss, send or apply a suggestion, and nothing SHALL reach any student.

#### Scenario: Controls
- **WHEN** the view is shown with suggestions
- **THEN** its only controls are navigation and retrying a failed read

### Requirement: Limits are stated with the suggestions
With or without suggestions, the view SHALL say that it is experimental and not pedagogically validated, that both lists are incomplete, that the ranking holds at most five topics, that only ended weeks and enrolled students count, and other explanations of the figures. It SHALL state the weeks covered when there is at least one and name the documents left out.

#### Scenario: Suggestions on screen
- **WHEN** at least one suggestion is shown
- **THEN** those statements are on the same screen

#### Scenario: Nothing to show
- **WHEN** the subject has no topic or the window holds no week
- **THEN** those statements and the documents left out are still on screen

#### Scenario: Documents left out
- **WHEN** a document has no topics or is counted from a later week
- **THEN** it is named with that reason

### Requirement: The figures are not presented as anonymous
The view SHALL say that the figures are aggregated but not anonymous, and that combining them, comparing reads of different weeks or using accounts created on purpose could reveal something about a person, above all in small groups.

#### Scenario: Any state with the view loaded
- **WHEN** the view is loaded
- **THEN** that statement is on screen

### Requirement: Every state is explained and accessible
The view SHALL handle loading, error with retry, forbidden, not available, no topics defined, no whole week and nothing to suggest. Titles and file names SHALL be shown as plain text. It SHALL work by keyboard and at 320 pixels, and an accessibility scan SHALL report no violation.

#### Scenario: No topics defined
- **WHEN** the subject has no topic
- **THEN** the view explains where topics come from and suggests nothing

#### Scenario: No whole week
- **WHEN** the window holds no week
- **THEN** the view says so and suggests nothing

#### Scenario: Hostile title
- **WHEN** a topic title holds markup
- **THEN** it appears as text

#### Scenario: Existing views
- **WHEN** the recommendations view is enabled
- **THEN** the dashboard, ranking and signals views are unchanged and the subject page gains one link
