## ADDED Requirements

### Requirement: The retrieval of a follow-up is contextualised with the previous turn of the same conversation
When the contextual retrieval is enabled and the conversation has a previous turn, the system SHALL build the text it embeds for retrieval from the current question and the previous turn of that same conversation, using only the local embedder. When the conversation has no previous turn, or the capability is disabled, the text embedded SHALL be the current question alone, exactly as before.

#### Scenario: A follow-up retrieves with the context of the previous turn
- **WHEN** an enrolled student asks "And the one without labels?" in a conversation whose previous question was about supervised learning
- **THEN** the retrieval uses a text built from both questions and the retrieved chunks can include the passage on unsupervised learning

#### Scenario: A first question is unchanged
- **WHEN** a student sends a message without a conversation or in a conversation with no previous turn
- **THEN** the embedded text and the retrieved chunks are identical to those obtained without the capability

#### Scenario: The capability is disabled
- **WHEN** the contextual retrieval is disabled
- **THEN** every turn is retrieved from the current question alone, whatever the history, and the history is read after the retrieval and only when a chunk is relevant, exactly as before

#### Scenario: The capability is off by default
- **WHEN** the setting `CHAT_RETRIEVAL_CONTEXT` is not defined
- **THEN** its value is `none` and no turn is contextualised

#### Scenario: An invalid value is refused at startup
- **WHEN** the setting `CHAT_RETRIEVAL_CONTEXT` has a value other than `none`, `v1`, `v2` or `v3`
- **THEN** the application refuses to start with a configuration error

#### Scenario: A previous refusal gives no context
- **WHEN** the answer of the previous turn was the controlled "no material" answer
- **THEN** the previous turn contributes nothing and the current question is retrieved alone

#### Scenario: A history window without the previous question gives no context
- **WHEN** the number of history messages that is read holds no user message
- **THEN** the current question is retrieved alone

### Requirement: The context is bounded and never displaces the question from the embedded window
The text embedded SHALL start with the current question and the context SHALL be at most 300 characters (the previous question at most 150, the sentence of the answer at most 150), so that when the combined text exceeds what the embedder reads the context is the part that is cut. A very short question can still be dominated by its context: this is a documented limit, not a guarantee.

#### Scenario: A long previous turn does not displace the question
- **WHEN** the previous turn is longer than what the embedder reads
- **THEN** the current question is fully part of the text that is embedded and only the context is cut

### Requirement: The context never comes from outside the student's own conversation
The previous turn SHALL be read only from the conversation that the student owns and that belongs to the requested subject, after the consent, enrolment and conversation checks of the turn, and SHALL NOT be taken from another conversation, another student or another subject. The search SHALL stay scoped by subject and by the acting student exactly as before.

#### Scenario: Another student's conversation is not visible
- **WHEN** a student sends a conversation identifier that belongs to another student
- **THEN** the response is the same 404 as before and no history is read or embedded

#### Scenario: A conversation of another subject is not visible
- **WHEN** a student sends a conversation identifier of a different subject from the one requested
- **THEN** the response is the same error as before and nothing of that conversation takes part in the retrieval

#### Scenario: Withdrawn consent or a deleted account is refused before any read
- **WHEN** the student has withdrawn the consent or the account no longer exists
- **THEN** the response is the same as before and no history is read

#### Scenario: A student who is not enrolled is denied before any read
- **WHEN** a student who is not enrolled in the subject sends a follow-up
- **THEN** the response is the same denial as before and no history is read

### Requirement: Contextual retrieval adds no external call, no stored data and no contract change
The contextualisation SHALL make no call to the language model or to any external service, SHALL store and log nothing new (neither the context text, nor its embedding, nor the previous turn), SHALL NOT change the prompt, the stored answers, the sources of an answer, the response schema, the database schema or the grants, and a failure of the history read SHALL be a failure of the turn handled like the other read failures, never a silent fallback that changes the retrieval.

#### Scenario: The number of model calls is unchanged
- **WHEN** a follow-up is answered with the capability enabled
- **THEN** the model receives exactly one generation call, as without the capability, and none is made when the retrieval finds nothing relevant

#### Scenario: The contract is unchanged
- **WHEN** a follow-up is answered with the capability enabled
- **THEN** the response has the same fields and status codes as `docs/api-spec.yml` and nothing about the context appears in it

#### Scenario: No relevant chunk still means no model call
- **WHEN** the contextualised retrieval finds no chunk above the relevance threshold
- **THEN** the controlled "no material" answer is returned without calling the model, as before

#### Scenario: A failed read of the history fails the turn
- **WHEN** the contextual retrieval is enabled and the read of the previous turn fails
- **THEN** the turn fails with the generic error of the other read failures and the retrieval is not silently run on the question alone, also for a turn that would have ended in the controlled refusal

#### Scenario: The embedder runs without an open transaction
- **WHEN** the contextual retrieval is enabled and the history has been read
- **THEN** the connection is given back before the first embedding

#### Scenario: A failure of the embedder does not log the context
- **WHEN** the embedder fails on a contextualised text
- **THEN** no log record contains the question or the context

#### Scenario: The vector search fails
- **WHEN** the vector search fails during a contextualised retrieval
- **THEN** the response is the same generic 503 as before, without details of the context
