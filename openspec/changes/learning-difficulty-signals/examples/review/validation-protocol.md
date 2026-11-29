# Validation protocol (declaration signal)

Nothing here shows that a signal detects real difficulty. It checks that the rule agrees with a
person's reading of fictitious text.

## Roles

| Role | Who | Must not |
|---|---|---|
| Catalogue reviewer | a teacher named by the owner | see the example sets |
| Writer and labeller of the held-out set | a different person | see the catalogue, `../*.json`, `../../reports/` |
| Measurer | the implementer | change rules or catalogue after seeing the held-out set |

## Deviation of 2026-11-28

No teacher or other person was available. The held-out set was written and labelled by an AI agent
blind to the catalogue. That is a technical check, not this protocol's pedagogical validation, which
remains pending and needs a new set.

## Held-out set

Fictitious only; no text copied from real students. Composition fixed **before** writing:

| Kind of conversation | Share |
|---|---|
| Plain questions with no difficulty | 30 % |
| The student states that they did not understand (varied wording) | 30 % |
| Study session, enumeration or curiosity with follow-ups | 15 % |
| Logistics, quotations, hedges, other people's words | 15 % |
| Difficulty without stating it | 10 % |

Size: enough for at least 30 positive predictions; with the shares above, about 150 conversations.
Also at least 100 single sentences. These shares are a proposal for the owner, not a measured mix of
real use, and the precision obtained depends on them.

## Labels

Per student, topic and conversation: *would you want to check this topic with the class because of
what the student wrote?* (yes/no). Per sentence: *is the student saying that they did not
understand?* (yes/no). Doubts are recorded, not forced.

## Measurement

Once, with the frozen catalogue. Report precision, recall, the number of positive predictions, the
interval of the precision (Wilson, 95 %) and every false positive and false negative by kind. Pass:
precision at least 0.8. With 30 predictions the interval is wide (about 0.63 to 0.90 at 24 of 30):
passing is weak evidence and must be said so. A second round needs a new held-out set.

## Not covered

Real students, real difficulty, other subjects or languages, effect on teaching. The follow-up chain
is validated separately with its own set and does not condition this signal.
