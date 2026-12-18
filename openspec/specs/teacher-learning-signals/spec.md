# teacher-learning-signals Specification

## Purpose
Lets the teacher who owns a subject see, in aggregate only, which topics of its material hold consultations matching a catalogue of expressions of difficulty, as something to check and never as a finding.

## Requirements

### Requirement: Only the owning teacher reads the signals
The system SHALL give the signals of a subject only to the teacher who owns it, and only while the activity, topics and signals switches are all on. Every switch SHALL be off by default.

#### Scenario: Owner with the switches on
- **WHEN** the owner reads the signals of the subject
- **THEN** the answer holds only data of that subject and of its enrolled students

#### Scenario: Another teacher
- **WHEN** a teacher who does not own the subject reads them
- **THEN** the answer is the same as for a subject that does not exist

#### Scenario: Student or anonymous
- **WHEN** a student or a caller without a session reads them
- **THEN** the request is refused with 403 or 401

#### Scenario: Switched off
- **WHEN** any of the three switches is off and the owner reads them
- **THEN** the answer is 404 and no message is read

### Requirement: Questions are matched against a fixed catalogue
The system SHALL compare case-folded, accent-free question text with the versioned catalogue by whole word sequences. A question SHALL declare non-understanding when it holds a declaration that lies inside one clause (punctuation ends a clause), is not inside an excluded phrase and is not negated, and SHALL be context-dependent when it holds a declaration or a context-dependent phrase and nothing but filler words remains.

#### Scenario: Accents and case
- **WHEN** a student writes "NO ENTENDÍ"
- **THEN** it matches the entry "no entendi"

#### Scenario: Hedge
- **WHEN** a student writes "si no entiendo mal"
- **THEN** it is not a declaration

#### Scenario: Yes before a declaration
- **WHEN** a student writes "si, no entiendo"
- **THEN** it is a declaration

#### Scenario: Pronoun and repetition forms
- **WHEN** a student writes "no lo entiendo" or "explicamelo de nuevo"
- **THEN** it is a declaration

#### Scenario: Logistics
- **WHEN** a student writes "me perdí la clase"
- **THEN** it is not a declaration

#### Scenario: Words of two clauses
- **WHEN** a student writes "No, entiendo perfectamente"
- **THEN** it is not a declaration

#### Scenario: Candidate expressions
- **WHEN** a student writes "explicámelo más fácil" or "no me sale"
- **THEN** it is a declaration

#### Scenario: Part of a word
- **WHEN** an entry appears only inside a longer word
- **THEN** it does not match

#### Scenario: Declaration with its own subject
- **WHEN** a student writes "no entiendo la tercera forma normal"
- **THEN** it declares and is not context-dependent

### Requirement: Denied declarations do not count
A declaration SHALL be dropped when, in its clause, a negating frame of the catalogue immediately precedes it ("no es que", "no digo que"). A statement that does not begin with "no" SHALL also be dropped after a negator ("no", "nunca", "jamas", "tampoco", "ni", "para nada", "en absoluto", "en ningun momento"), with "ya", "mas" or "yo" allowed in between. A request to explain again SHALL be dropped only by a frame or a refusal ("no hace falta que"). Other ways of negating are not recognised.

#### Scenario: Denied difficulty
- **WHEN** a student writes "no estoy perdido, entendí todo" or "ya no me confundo"
- **THEN** it is not a declaration

#### Scenario: Negation in another clause
- **WHEN** a student writes "no, estoy perdido" or "no me confundo con eso, pero no entiendo los indices"
- **THEN** it is a declaration

#### Scenario: Polite request
- **WHEN** a student writes "¿no me lo explicas de nuevo?"
- **THEN** it is a declaration

### Requirement: Only a bounded part of a question is read
Of a question longer than 600 characters only whole words of its first 300 and last 300 characters SHALL be read, and the two parts SHALL NOT join into one clause. Reading SHALL NOT decompose characters into longer sequences.

#### Scenario: Very long question
- **WHEN** a question of 2000 characters declares only in its middle, or only at its end
- **THEN** the middle one is not read and the one at the end is

#### Scenario: Characters that expand under decomposition
- **WHEN** a question is made of characters that decompose into many
- **THEN** reading it costs no more than reading its length in characters

#### Scenario: Long hostile question
- **WHEN** a question of 2000 characters repeats the beginning of many entries
- **THEN** it is matched without error and without a cost that grows with the number of entries

### Requirement: A question belongs to topics by citation or by the preceding turn
A context-dependent question SHALL take the topics of the immediately preceding turn of its conversation, when that turn is at most 30 minutes earlier and has topics. Any other question SHALL take the topics of its own cited pages. Otherwise it SHALL belong to none. Only a `cited` answer, a ready document and answers on or after its counting start SHALL give topics.

#### Scenario: Follow-up without material
- **WHEN** "dame un ejemplo" gets the no-material answer two minutes after a cited answer
- **THEN** it belongs to the topics of the previous turn

#### Scenario: Follow-up that cites something else
- **WHEN** a context-dependent question gets an answer citing another topic
- **THEN** it belongs to the topics of the previous turn, not to the cited one

#### Scenario: Own subject and no material
- **WHEN** "no entiendo los indices" gets no material after a cited question about transactions
- **THEN** it belongs to no topic

#### Scenario: Unrelated question in between
- **WHEN** a turn with no topic separates a cited question from a follow-up
- **THEN** the follow-up belongs to no topic

#### Scenario: Gap
- **WHEN** the preceding turn is 30 minutes earlier, or 31
- **THEN** at 30 the topics are inherited and at 31 nothing is

#### Scenario: Two conversations
- **WHEN** a student alternates between two conversations
- **THEN** each conversation inherits only from itself

#### Scenario: Messages that are not a turn
- **WHEN** the messages of one time are not exactly one question and one answer
- **THEN** they give no topic and end any inheritance

#### Scenario: Sources only retrieved
- **WHEN** an answer has no valid citation marker
- **THEN** its sources give no topic

#### Scenario: Several topics
- **WHEN** an answer cites pages of two topics
- **THEN** the question belongs to both

#### Scenario: Changed page ranges
- **WHEN** the page ranges of a document change
- **THEN** only turns from the weeks after the week of the change give or inherit its topics

### Requirement: One document never moves another document's figures
Whether a turn belongs to a topic SHALL depend only on stored messages and on that topic's document.

#### Scenario: Another document deleted or edited
- **WHEN** a document is deleted, or its topics are edited or first defined
- **THEN** the figures of topics of other documents over the same weeks do not change

### Requirement: A signal is a match with the catalogue
"Declares non-understanding" means a match that survives the rules above; it is not a finding about the student. A student SHALL have a signal for a topic when at least one question of theirs that belongs to it declares non-understanding, and SHALL count once per topic. A student has asked about a topic when at least one of their questions belongs to it. Neither the number of questions nor follow-ups without a declaration SHALL give a signal.

#### Scenario: Popular topic without signals
- **WHEN** many students ask one clear question each about a topic
- **THEN** the topic is not listed

#### Scenario: Declaration
- **WHEN** a student writes that they did not understand and the question belongs to a topic
- **THEN** the student has a signal for it

#### Scenario: Follow-ups without a declaration
- **WHEN** a student asks about a topic and follows up five times without declaring anything
- **THEN** the student has no signal

#### Scenario: One heavy student
- **WHEN** one student declares many times in several conversations
- **THEN** that student counts once

#### Scenario: Declaration with no topic
- **WHEN** a declaring question belongs to no topic
- **THEN** no topic gets a signal

### Requirement: A listed topic has at least five students on each side
A topic SHALL be listed only when at least 5 students who asked about it have a signal and at least 5 do not; this SHALL NOT be presented as preventing inference.

#### Scenario: Four with a signal
- **WHEN** 4 students have a signal and 20 do not
- **THEN** the topic is not listed

#### Scenario: Almost everyone
- **WHEN** 12 students have a signal and 4 do not
- **THEN** the topic is not listed

#### Scenario: Both groups large enough
- **WHEN** 6 students have a signal and 7 do not
- **THEN** the topic is listed with 13 students asking and 6 with a signal

#### Scenario: Order
- **WHEN** two topics are listed
- **THEN** they are ordered by document and page, whatever their figures

### Requirement: The response holds only listed topics and aggregate context
The response SHALL hold the window, the minimum group, the inheritance gap, the catalogue version, the number of topics defined, the document lists of the topic ranking and the listed topics, each with its topic, document, pages, counting start, students who asked and students with a signal. It SHALL NOT hold question or answer text, student identifiers, per-student or per-rule figures, or anything about withheld topics.

#### Scenario: A withheld topic
- **WHEN** one topic is listed and another is withheld
- **THEN** the response holds nothing about the withheld one, not even that it exists

### Requirement: The window and guards of the topic ranking apply
The signals SHALL use only whole ended weeks, at most 12, after the last unenrolment, of students currently enrolled and eligible (capability `metrics-student-eligibility`); SHALL take no window parameter; SHALL read no message text when the subject has no topic or fewer than 10 students asked in the window; SHALL read nothing outside the window; SHALL read in one read-only snapshot; and SHALL store nothing.

#### Scenario: Open week
- **WHEN** the only signals are in the current week
- **THEN** no topic is listed

#### Scenario: Unenrolment
- **WHEN** an enrolment is removed
- **THEN** earlier weeks no longer count

#### Scenario: Not enrolled or another subject
- **WHEN** questions belong to a student who is not enrolled, or to another subject
- **THEN** they count for nothing

#### Scenario: Too few students or no topic
- **WHEN** nine students asked in the window, or the subject has no topic
- **THEN** nothing is listed and no text is read

#### Scenario: Concurrent write
- **WHEN** a turn is written while the signals are computed
- **THEN** the figures come from one snapshot

#### Scenario: Deleted conversation
- **WHEN** a student deletes a conversation
- **THEN** it counts no more

#### Scenario: Parameters
- **WHEN** a request carries dates or thresholds
- **THEN** they change nothing

### Requirement: Question text stays inside the computation
The system SHALL analyse the text of questions only, only to derive the signals, and SHALL NOT return, store or log it. It SHALL use an answer only to extract its citation metadata, to know which sources it cited; no other part of an answer SHALL be matched or reach the computation. It SHALL send nothing to an external service or a model.

#### Scenario: Answer that quotes a declaration
- **WHEN** an answer contains "no entiendo" and the question does not
- **THEN** no signal is derived and the computation receives of that answer only its citation markers

#### Scenario: Instructions inside a question
- **WHEN** a question holds markup or instructions
- **THEN** it is only matched as text and appears nowhere in the response or the logs

#### Scenario: Failure while computing
- **WHEN** the computation or the database read fails
- **THEN** the error and the logs hold no question text and the view offers to retry

### Requirement: The view presents signals as something to check
The view SHALL write the rule and how a question is linked to a topic once, list topics with their figures and show the documents left out. It SHALL state that the figures are not evidence of non-understanding and not anonymous. It SHALL NOT give a score, a grade, a level of difficulty or the rule behind a topic. It SHALL work by keyboard and at 320 pixels.

#### Scenario: A list with rows
- **WHEN** at least one topic is listed
- **THEN** the statements and what the next requirement lists are on screen with it

#### Scenario: A student opens the address
- **WHEN** a student opens the address of the page
- **THEN** no signals are requested or shown

#### Scenario: One request
- **WHEN** the owner loads the page
- **THEN** the signals are requested once

#### Scenario: Public switches off
- **WHEN** any of the three public switches is off
- **THEN** there is no link, page or request, and the subject page is as before

#### Scenario: Nothing to show
- **WHEN** no topic meets the figures rule
- **THEN** the view says there is not enough to show and does not say that there are no difficulties

#### Scenario: Entry point
- **WHEN** the three public switches are on
- **THEN** the teacher's subject page offers one link to the view and the dashboard and ranking pages have no new element

#### Scenario: Existing views unchanged
- **WHEN** the signals are enabled
- **THEN** the five dashboard metrics and the topic ranking show the same figures as before

### Requirement: The view says what it leaves out
The view SHALL say, with or without rows: that the list is incomplete; that a topic needs at least 10 students; that one where almost everyone has a signal may not be shown; what can be missed or wrongly counted, denials included; that only the start and end of very long questions are read; that a question can count for several topics. It SHALL name other explanations (unhelpful answer, missing material, assessment week, study habits, ways of writing).

#### Scenario: A hard topic is withheld
- **WHEN** one topic is listed and another, where almost everyone has a signal, is not
- **THEN** the view says that such a topic may not be shown, without saying whether there is one
