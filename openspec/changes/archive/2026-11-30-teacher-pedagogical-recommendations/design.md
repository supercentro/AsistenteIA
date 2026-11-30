# Design

## Context

See `proposal.md`. Facts of the code at `main` `94c79a2` that shape the approach:

- `GET /subjects/{id}/activity/topics` (`TopicRankingResponse`) and `.../activity/signals`
  (`LearningSignalsResponse`) take no parameter, compute on read and store nothing. Both compute the
  window with the same rule and share topic identifiers, `topics_defined`,
  `documents_without_topics` and `restarted_documents`.
- The ranking holds at most five topics with at least 5 students behind each. A signal topic needs at
  least 5 students with a signal **and** 5 without, so one where almost everyone has a signal is
  withheld.
- The frontend already has `topicService.ranking`, `signalService.list`, `TopicsNotAvailable`, `ForbiddenPage`, lazy teacher pages and three public
  switches in `lib/features.ts`.

## Goals / Non-Goals

**Goals:** suggestions that are a fixed function of figures the teacher can already read, with the
evidence beside each one.

**Non-Goals:** any server-side logic; any judgement of how much is "enough"; reconciling the two
sources into one conclusion.

## Decisions

### D1. Alternative A: compose in the browser (owner, 2026-11-30)

A pure module maps the two responses to two lists. No endpoint, schema or migration.
Alternative B (an endpoint with one database snapshot and a server switch) was not chosen: it
changes the contract for no new figure. **Consequence:** the two reads are separate transactions;
see D4. **Architecture note:** the composition rule lives only in the client, so turning the view off
needs a frontend build; the server can only turn off the sources.

### D1b. Own query keys (found at implementation)

The view calls the same two services through a hook of its own, with its own React Query keys.
Reusing `useTopicRanking` and `useLearningSignals` would share their cache: moving between this view
and the ranking or signals views could show a response read for the other one, without a request,
changing what those views promise. Same options as the siblings (once per visit, `gcTime: 0`, no
retry, no refetch). While either read is in flight, also on retry, nothing is composed, so a new
response is never paired with an old one.

### D2. Rules

| Source row | Section | Suggestion |
|---|---|---|
| ranked topic | Deepen | one "deepen" and one practice idea |
| signal topic | Reinforce | one "reinforce" and one practice idea |

That is the whole rule: **presence**, no threshold, ratio or comparison of its own. Each section is a
function of one response only; no code path combines the figures of the two rows of a topic (the
consistency check of D4 reads their material data only). Order in each section:
file name (case-folded), then first page, then title, then topic identifier. The ranking's own order
by figure is deliberately not kept (no priority).

### D3. Practice is part of each suggestion

The owner asked for three kinds. Practice is not a third list: it has no evidence of its own, so it
appears inside each suggestion with that suggestion's basis. A separate list would repeat topics and
invite combining the two bases. Confirmed by the owner on 2026-11-30 (step 0 report).

### D4. Show suggestions only when the two reads describe the same material

The two reads are separate transactions. Suggestions are composed only when both give the same
window (`start`, `end`, `weeks`), the same `topics_defined`, the same documents without topics (id,
name, reason), the same restarted documents (id, name, `counting_from`), and the same data
(title, document, name, pages, counted since) for every topic present in both. Otherwise nothing is
suggested and retry reads both again. The first version compared only the window and the count,
which let a range edit between the reads through (independent review, 2026-11-30).

**Residual:** a change that shows in none of those fields, between two reads sent at the same time,
is not detected. In particular **any change of titles alone**: saving the topics of a document gives
every topic a new id, so the two responses share no id to compare and no week restarts. Replacing a
file by one in the same state is not detected either. The screen could then show the same pages under
two titles. The comparison of topics present in both is defensive: this backend does not change a
topic while keeping its id. The contract has no version of the material and the backend is not
changed.

### D5. Absence

A topic missing from a source produces nothing: no row, no "no difficulty", no "little consulted".
The deepening text does not change with signals. The permanent note states the cut of five of the
deepen list and that a topic may not be listed for reinforcement with few students or when almost
all used those phrases.

### D6. Switch (approved on 2026-11-30)

`VITE_TEACHER_RECOMMENDATIONS_ENABLED`, default `false`, only the exact value `true`, and effective
only with `teacherSignalsEnabled()`. `docs/frontend-standards.md` §5 requires the owner's approval
for a new public variable: **given on 2026-11-30** (step 0 report), and the variable is listed in
that section. Without a switch of its own
the view would appear wherever signals are on, against "off by default". It is not a security
control.

### D7. Where

Route `/subjects/:subjectId/activity/recommendations`, lazy, teacher guard as the sibling pages; one
link on the subject page. The dashboard, ranking and signals pages are not touched.

### D8. Copy (final approval by the owner on 2026-11-30, as implemented)

As implemented, with two points for that review: the sentence «Que se consulte mucho muestra
interés, no dificultad.» appears once at the head of the deepen section, not inside each evidence
line; and one loading text not in the table was added, «Cargando sugerencias…». The practice
texts read «la página 3» or «las páginas 1 a 4». The empty states and the left-out documents reuse
the texts of the ranking view.

| Use | Draft |
|---|---|
| Link / title | «Ver sugerencias para la clase» / «Sugerencias para la clase» |
| Experimental | «Función experimental. Estas sugerencias no fueron validadas por docentes.» |
| Decision | «Son ideas opcionales. Vos decidís si corresponde hacer algo.» |
| Deepen heading | «Para profundizar (temas más consultados)» |
| Deepen text | «Podrías profundizar este tema.» |
| Deepen evidence | «{n} respuestas citaron material de este tema. Que se consulte mucho muestra interés, no dificultad.» |
| Reinforce heading | «Para reforzar (posible dificultad, a verificar)» |
| Reinforce text | «Conviene verificar este tema con la clase y, si hace falta, reforzarlo.» |
| Reinforce evidence | «De {a} estudiantes que preguntaron, {s} usaron al menos una vez una frase de no entender o de pedir otra explicación.» |
| Weeks | «Semanas del {inicio} al {fin}» (the text the dashboard already uses) |
| How reinforce is counted | «Se cuenta con una lista fija de expresiones: puede omitir estudiantes y también incluir a quienes quisieron decir otra cosa.» with the link «Ver temas para revisar» |
| Practice (interest) | «Idea de práctica, por interés: proponer una actividad de aplicación sobre las páginas {p}.» |
| Practice (difficulty) | «Idea de práctica, por posible dificultad: proponer un ejercicio breve sobre las páginas {p} y revisarlo en clase.» |
| Absence | «Que un tema no aparezca no significa que se haya entendido: si casi todos usaron esas frases, no se muestra.» |
| Nothing to reinforce | «No hay datos suficientes para sugerir temas para reforzar. Esto no significa que no haya temas para repasar.» |
| Nothing to deepen | «Ningún tema reúne datos suficientes para mostrarse.» |
| Windows differ | «Los datos cambiaron entre las dos consultas. Volvé a intentar.» |
| Limits | «Las listas son incompletas: solo hay temas de documentos con temas, el ranking muestra hasta cinco y los grupos chicos no se muestran. Las cifras pueden deberse a una evaluación cercana, a material que falta, a una respuesta que no ayudó o a la forma de preguntar.» |
| Anonymity | «Las cifras son agregadas, pero no son anónimas: en grupos pequeños podría deducirse información sobre una persona.» |

All strings go in `lib/strings.es.ts`. Titles and file names are rendered as text (untrusted
bookmark data). No model sees anything, so there is no prompt-injection surface.

**Changed after the independent review of 2026-11-30 and included in the final approval** (the
table above keeps the earlier, provisionally approved draft): the anonymity sentence names combining
figures, reads of different weeks and accounts created on purpose, not only small groups; the
absence note states both reasons a topic may be missing and the 5 and 5 rule; the reinforce
evidence names the three families of phrases and "about this topic"; the how-counted note adds
students who already solved their doubt and that it is not evidence of not having understood; the
limits add that only ended weeks and enrolled students count. The exact texts are locked by a test.

### D9. Error handling

Same mapping as the sibling pages: 403 forbidden; 404 or 422 from **either** read gives the
not-available view; 401 follows the session flow; anything else shows the error with retry. Server
messages are never displayed or logged (`docs/frontend-standards.md` §3).

## Risks / Trade-offs

- [Over-trust: fixed texts read as expert advice] → "optional", "to verify" and "experimental" on
  screen; copy approval; no pedagogical validation exists, so real use stays blocked.
- [Signal quality: synthetic precision 0.93, recall 0.47 (TD-081)] → "reinforce" asks to verify
  first; evidence shown.
- [A withheld hard topic read as fine] → D5 note and scenarios; cannot be removed.
- [Deepen suggested on a topic that is in fact hard and withheld] → harmless direction, covered by
  the same note.
- [Not anonymous figures presented as actionable: TD-069, TD-071, TD-073, TD-074, TD-078, TD-079] → no new
  figure or request; the risk is registered at implementation as an addition to those entries, not
  mitigated.
- [Usually empty for a small class: 5 students to rank, at least 10 to list a signal] → explained
  states; no threshold is lowered.
- [Cost: one visit runs both computations (about 2.6 s and 3.6 s at 50,000 answers; more than 11 s
  at 200,000; TD-076, TD-082)] → both requested once, no polling; stays within the existing risks.
- [The two reads can disagree (D4)] → sections never combined.

## Migration Plan

Frontend only. Enable: build with the four switches `true` against a backend with its three on,
fictitious data only. Rollback: build with the switch off, or revert; no data to undo.

## Open Questions

- Who will be the teacher that reviews the suggestions and the catalogue before any real use (also
  pending from Feature 4). It does not change what is built now.
