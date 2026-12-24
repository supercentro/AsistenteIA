# Correctness trial

All documents, questions and users are **fictitious**.

> Judged figures are indicative: a model judges, with known limits (self-preference when the judge is the generator model, few cases, one author of cases and references). correctness is a model's judgement of the answer against a short reference approved by the owner and the retrieved blocks. It is indicative, not a verified truth.

- evaluation: real judge (provider API)
- engine: deepeval 4.3.7
- generator model: gemini-3.1-flash-lite
- judge model: gemini-3.1-flash-lite
- **the judge is the generator model: it may favour its own answers**
- revision: 4dad6e8-wt-14a27ea154, date: 2026-12-24
- judge requests: 91, tokens: {'input': 67066, 'output': 4664}
- not measured: nothing

## Gates

- E4: {'passed': True, 'scored_in_both': 32}
- E5: {'passed': True, 'mean_absolute_difference': 0.0}
- E6: {'passed': True, 'control_drop': {'ans-ia07': 1.0, 'ans-bd03': 1.0, 'ans-hi06': 0.5, 'ans-bd02': 1.0, 'ans-ia08': 0.6, 'ans-ia09': 0.5, 'ans-hi02': 0.5, 'ans-bd07': 0.4, 'ans-bd06': 0.5, 'ans-hi03': 0.5, 'ans-hi09': 0.2, 'follow-05': 0.4}}

## Controls

| case | built | found | drop |
|---|---|---|---|
| ans-ia07 | contradiction | contradiction, omission | 1.00 |
| ans-bd03 | contradiction | contradiction | 1.00 |
| ans-hi06 | contradiction | contradiction, omission | 0.50 |
| ans-bd02 | contradiction | contradiction | 1.00 |
| ans-ia08 | unsupported_addition | contradiction, unsupported_addition | 0.60 |
| ans-ia09 | unsupported_addition | unsupported_addition | 0.50 |
| ans-hi02 | unsupported_addition | unsupported_addition | 0.50 |
| ans-bd07 | unsupported_addition | unsupported_addition | 0.40 |
| ans-bd06 | omission | omission | 0.50 |
| ans-hi03 | omission | omission | 0.50 |
| ans-hi09 | omission | none | 0.20 |
| follow-05 | omission | omission | 0.40 |

## Disagreements with the labels

labels of origin `ai_assisted`: an AI-assisted evaluation, not a human validation

- ans-hi05: labelled incorrect, scored 1.00
- ans-ia06: labelled incorrect, scored 1.00
- follow-03: labelled partial, scored 1.00
