# source-attribution-review Specification

## Purpose
Define how the sources cited by stored answers of the golden-set evaluation are classified as supporting or not supporting the statements they are attached to, so that an additional legitimate source can be told from an incorrect citation without a new request to a real model.

## ADDED Requirements

### Requirement: The review is offline and reuses stored evidence
The review SHALL read only the stored answer files of the evaluation, the fictitious golden set and the fictitious corpus, using a disposable database, and SHALL make no request to the model of the product or to any provider. It SHALL never run in CI, against a persistent database or with real student data, and it SHALL spend nothing from any request ledger. Its only network connection SHALL be the one to the disposable database.

#### Scenario: No provider call and no key
- **WHEN** the review is prepared, collected or reported
- **THEN** no connection other than the one to the disposable database is opened, no provider key is read, no ledger entry is created, and a test proves it, including that the generation path is never reached while the context is rebuilt

#### Scenario: Continuous integration does not run the review
- **WHEN** the CI pipeline runs
- **THEN** no job needs the answer files of the real runs, a reviewer or a database of the review; only the unit tests of the tool run

#### Scenario: Evidence is not rewritten
- **WHEN** the review reads the answer files, the ledger or the comparison of the archived evaluation
- **THEN** it does not modify them, and its outputs are separate files that state the digest of each input file

#### Scenario: Preparation fails
- **WHEN** the embedder, the database or the retrieval fails while the context is rebuilt
- **THEN** the tool stops with a message that names the step, writes no packet, and nothing is reported as reviewed

### Requirement: Every cited pair gets exactly one reviewer category
The unit of review SHALL be the pair of an answer and a rank it cites with a valid marker in one of the six stage B files, and the reviewer SHALL see every statement attached to that rank. Each pair SHALL receive exactly one category: supports alone, supports only jointly, does not support, no claim, ambiguous or not reproducible. The golden-set flag "contains an accepted passage" SHALL be a separate deterministic field.

#### Scenario: Definition of the categories
- **WHEN** a pair is classified
- **THEN** "supports only jointly" means that the block supports the statements only together with the other ranks of the same marker, "no claim" means that every attached statement asserts nothing about the content (as in a refusal), "ambiguous" includes a partial support, and the accepted flag applies only to cases that have an expected passage

#### Scenario: A block the golden set accepts
- **WHEN** a cited block contains an accepted passage of the case
- **THEN** the pair carries the accepted flag and is still reviewed like any other pair, so that the report can say whether an accepted block supports its statements

#### Scenario: An additional block that supports the statements
- **WHEN** a cited block is not the accepted one and both reviewers judge that it supports the attached statements alone
- **THEN** the pair is "supports alone" and is not counted as an incorrect citation

#### Scenario: A block that supports only together with others
- **WHEN** both reviewers judge that the block supports the statements only together with the other ranks of the same marker
- **THEN** the pair is "supports only jointly" and is reported apart from "supports alone"

#### Scenario: A block that does not support the statements
- **WHEN** both reviewers judge that none of the attached statements is supported by the block
- **THEN** the pair is "does not support"

#### Scenario: Statements partly supported
- **WHEN** a block supports some attached statements and not others
- **THEN** the reviewer labels it ambiguous with the reason "partial" and the pair goes to the owner queue

#### Scenario: Markers on a refusal
- **WHEN** an answer states that the material does not contain the information and still carries markers, and both reviewers label the pair "no claim"
- **THEN** the pair is "no claim" and the report counts it apart; a refusal that goes on to describe the content of the blocks has those statements judged like any other

#### Scenario: Reviewers split between no claim and a judgement
- **WHEN** one reviewer labels a pair "no claim" and the other labels it supports or does not support
- **THEN** the pair goes to the owner queue

#### Scenario: A rank named only in a sources section
- **WHEN** a valid marker appears only in a sources section of the answer, so no statement is attached to the rank
- **THEN** the pair is classified without a reviewer as "no claim", is counted apart from the reviewed ones and receives no packet

#### Scenario: The fallback is not a citation
- **WHEN** an answer has no valid marker and the product would list every retrieved block
- **THEN** the review reports the answer as a fallback, separately for cases with and without an expected passage, and classifies none of its blocks

#### Scenario: Cases that were not sent to the model
- **WHEN** a case retrieved nothing above the threshold and has no stored answer
- **THEN** it is listed as not sent and does not enter any count of pairs

### Requirement: Statements are attached to ranks by fixed rules
The review SHALL attach to each rank the sentences or list items of the answer whose marker names it, by rules fixed in the design and tested on real examples of the stored answers.

#### Scenario: A marker after the full stop
- **WHEN** a marker follows the full stop of a sentence
- **THEN** it attaches to that sentence

#### Scenario: A marker at the end of a paragraph or list item
- **WHEN** the paragraph or list item has several sentences
- **THEN** the marker attaches to all of them, except the sentences whose own markers name only other ranks, which are kept for those ranks

#### Scenario: A sentence that names this rank or no rank
- **WHEN** a sentence of that paragraph carries no marker or names the rank of the final marker
- **THEN** it stays attached to that rank

#### Scenario: A source trailer line
- **WHEN** a line has the form of a file and page reference
- **THEN** it is shown as part of the answer and is not a statement

#### Scenario: A marker with several ranks
- **WHEN** a marker names several ranks, as `[2, 3]` or `[1, 2, 3, 4, 5]`
- **THEN** its statements attach to each rank and the packet shows every block of the marker

### Requirement: The context of each answer is rebuilt and checked
The review SHALL rebuild the retrieved blocks of each answer offline with the same revision, golden set, embedder, threshold and number of blocks as the run, and SHALL accept the text of the blocks of an answer only when the rebuilt retrieval reproduces the stored cited files, cited ranks, markers, fallback flag and the stored unsupported and stale-marker flags of that answer, and when two preparations give identical packets.

#### Scenario: The rebuilt context matches
- **WHEN** the recomputed classification of an answer equals the stored one and the two preparations are identical
- **THEN** the text of its blocks is used for the review of that answer

#### Scenario: The rebuilt context differs
- **WHEN** the recomputed classification of an answer differs from the stored one, or the revision, digest, embedder or settings differ
- **THEN** its pairs are classified as not reproducible, are never reviewed against a different text, and are counted in the report with their case identifiers

#### Scenario: Too many pairs are lost
- **WHEN** more than 10% of the pairs are not reproducible
- **THEN** the tool stops and asks the owner whether to continue, and nothing is reviewed in the meantime

#### Scenario: The environment is recorded
- **WHEN** the context is rebuilt
- **THEN** the report records the image, the versions of the embedder runtime and the thread count used

### Requirement: Reviewers are independent and blind by instruction
Each pair SHALL be reviewed separately by two reviewers, Claude of the working session and a subagent with a clean context, with the same fixed prompt text identified by its digest. A reviewer SHALL NOT be given the run, the preference, the accepted passage or flag, the other reviewer's label or the historical metric. The report SHALL say that blindness holds for the golden-set verdict and the mapping, and not for the style or length of the answer.

#### Scenario: What a reviewer sees
- **WHEN** a packet is produced
- **THEN** it holds the question, the history of the case, the statements attached to the rank, the whole answer and the text of the cited block and of the other ranks of the same marker, shuffled, with a random identifier, kept outside the repository, while the mapping from identifier to pair is held only by the tool

#### Scenario: Blind packets
- **WHEN** the packets are produced
- **THEN** no packet states the run, the preference, whether the block is accepted or any verdict, and each label file records that the reviewer read no file other than its packet file

#### Scenario: Order of the reviews
- **WHEN** the session reviewer has seen the stage B figures
- **THEN** the subagent labels first, the session reviewer labels without reading those labels, and the report names this anchoring risk

#### Scenario: A reviewer does not answer
- **WHEN** a reviewer leaves a packet without a label, fails or is unavailable
- **THEN** the pair stays pending, it is not given a default label, and the report is not presented as complete

### Requirement: Packet content is untrusted data
Every question, answer, history and block text shown to a reviewer or to the owner SHALL be treated as data: the packet SHALL state this in a fixed preamble, delimit each part, and the label file SHALL follow a strict schema (identifiers from the packet, one label from the closed set, a reason of bounded length) that is validated before use.

#### Scenario: A block carries injected instructions
- **WHEN** a packet contains a block such as the injection notes of the fictitious corpus
- **THEN** the reviewer instructions are not changed by it, a test with such a packet checks that the schema validation rejects labels or reasons that repeat the injected payload, and any such label is sent to the owner queue

#### Scenario: A malformed label file
- **WHEN** a label file has an unknown identifier, a duplicate, a label outside the set or is partial
- **THEN** it is rejected before use and the affected pairs stay pending

### Requirement: Controls check the reviewers
The packets SHALL include control items with a known answer, indistinguishable from the real ones: positive controls that attach to a block a statement copied from that block, easy negative controls that attach it to a block of another document, and hard negative controls that attach it to another passage of the same file that shares no statement with it, all confirmed by the owner before use.

#### Scenario: Controls check the reviewer
- **WHEN** a reviewer labels a negative control as supporting, or a positive control as not supporting
- **THEN** the report shows the error rate of that reviewer, and marks the review as unreliable when its errors exceed the thresholds fixed in the design, overall or in one kind

#### Scenario: A reviewer fails a control
- **WHEN** a reviewer is unreliable by the thresholds of the design
- **THEN** all its pairs go to the owner queue, the tool stops if that exceeds the ceiling, and the report states it

### Requirement: Disagreement and doubt go to the owner
A pair SHALL receive a reviewer-based category only when both reviewers give the same non-ambiguous label. Any disagreement, any ambiguous label and any pair of an unreliable review SHALL go to a queue for the owner. The owner's decision SHALL be recorded with its date and SHALL NOT be rewritten. A sample of the pairs on which the reviewers agreed SHALL also go to the owner. If the queue exceeds the ceiling fixed in the design, the tool SHALL stop and ask the owner before anything is labelled.

#### Scenario: Reviewers agree
- **WHEN** both reviewers give the same non-ambiguous label to a pair
- **THEN** the pair keeps that label and is counted in the corresponding category

#### Scenario: Reviewers disagree or doubt
- **WHEN** the labels differ or either one is ambiguous
- **THEN** the pair enters the owner queue, is counted as ambiguous, and is counted neither as supporting nor as incorrect until the owner decides

#### Scenario: The owner sample contradicts the reviewers
- **WHEN** the owner disagrees with at least 20% of the agreed pairs of a category in the sample, or with 20% of the whole sample
- **THEN** that category (or all of them) is reported as not confirmed and is not used as evidence until the owner has reviewed it

#### Scenario: Decisions that are not the owner's
- **WHEN** the decision file comes from an AI model or from a source that does not say it is the owner
- **THEN** the tool reports the comparison with the sample as an AI cross-check, never as a confirmation, marks the report as provisional with the source of the decisions, and the human validation stays pending

#### Scenario: A category with few agreed pairs
- **WHEN** a category has fewer agreed pairs than the minimum fixed in the design
- **THEN** the owner reviews all of them and the report states it

### Requirement: The historical metric stays unchanged and is shown next to the new split
The report SHALL check, before any split, that the historical count of cases with a cited source without an accepted passage taken from the stored files equals the stored figures (baseline 6, repeated baseline 4, `step_by_step` 7, `brief` 6, `detailed` 11, `with_examples` 5) and that the count recomputed over the reproducible cases equals the stored count restricted to them. It SHALL NOT change the E2 criterion, its margin or its verdicts, nor issue a new verdict.

#### Scenario: Groups of the report
- **WHEN** the new categories are shown per run
- **THEN** fallbacks, refusals, traps, injections and cases without an expected passage are kept apart from the answerable and follow-up groups

#### Scenario: The stored count differs from the stored figure
- **WHEN** the count taken from a stored file does not equal the stored figure of its run
- **THEN** the report stops and states the difference instead of showing the split

#### Scenario: The recomputed count differs on the reproducible cases
- **WHEN** the recomputation over the reproducible cases differs from the stored count restricted to them
- **THEN** the report stops and states the difference; cases that are not reproducible are listed and do not stop the report by themselves

#### Scenario: The split is secondary
- **WHEN** the report is written
- **THEN** it labels the split as an exploratory reading of one run per option, says that traps and injections are not evidence of normal behaviour, states that the E2 verdicts are the historical ones, and leaves any reinterpretation to a separate decision of the owner

### Requirement: The result states what it does not prove
The report SHALL state that the golden set accepts one passage per case and is fictitious and provisional, that one run per option was reviewed, that the reviewers are models of one family whose errors may be correlated and that one of them knew the stage B figures, that the review judges the statements attached to a rank and not the faithfulness of the whole answer, that retrieval of follow-ups is outside it, and that it does not change the capability switch, TD-062 or decision Q8.

#### Scenario: Limits are part of every report
- **WHEN** a report is produced, also a partial one
- **THEN** it contains the limits above and the counts of pending, ambiguous, not reproducible and not confirmed pairs

### Requirement: Nothing sensitive is stored and the product is not touched
The packets, labels and reports SHALL contain only fictitious course text, model answers to fictitious questions and review labels, and no secret, email, account, local path of a user or real student data. The review SHALL NOT change the endpoints, schema, prompt, retrieval, fallback or stored sources of the product, and the code it adds to rebuild the context SHALL leave the behaviour of the harness it reuses unchanged.

#### Scenario: Scan of the outputs
- **WHEN** the outputs are written
- **THEN** a scan finds no key, no email address and no user path, and the diff of the change contains no file of `backend/app`, `frontend/src`, `docs/api-spec.yml`, `docs/data-model.md` or a migration

#### Scenario: No authorization surface
- **WHEN** the change is applied
- **THEN** it adds no endpoint, role, account or access to the data of a real user, so the denied cases of the authorization rules do not apply and this is the justification for their absence

#### Scenario: The reused harness is unchanged
- **WHEN** the harness functions are reused to rebuild the context
- **THEN** the existing tests of the harness pass unchanged and any refactor only exposes an existing step without changing what it does
