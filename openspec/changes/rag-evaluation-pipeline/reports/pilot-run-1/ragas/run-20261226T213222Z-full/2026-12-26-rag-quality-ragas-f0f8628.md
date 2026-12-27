# RAG quality scoring

All documents, questions and users are **fictitious**.

> Judged figures are indicative: a model judges, with known limits (self-preference when the judge is the generator model, few cases, one author of cases and references).

- source report: 2026-12-26-rag-evaluation-answers-f0f8628.json
- source sha256: d0f272daf5b3fe9250cf47171944ef21cfd18bdc0d5a4f783ae84a4b2c5be4d0
- generator model: gemini-3.1-flash-lite
- source revision: f0f8628
- embedder: local
- golden set version: v0.2-draft
- golden set digest: 568aef76a3d0da4b99e27698ba4cb71077f94b9fda427576f58cc727cf924c3d
- reference version: v0.2-refs-3
- reference digest: 164b42038be05ee8cd8218aff2d76a06431307aa078c1ca5e26f2bb95136521e
- judge model: gemini-3.1-flash-lite
- tool: ragas
- tool version: 0.4.4
- metric settings: {'answer_relevancy_strictness': 1, 'reference_coverage_mode': 'claims of the reference found in the answer', 'embeddings': 'paraphrase-multilingual-MiniLM-L12-v2', 'max_output_tokens': 4096, 'temperature': 0.01, 'top_p': 0.1, 'safety_filters': 'off', 'follow_up_relevancy': 'approved standalone question', 'source_footer': 'removed', 'abstentions': 'apart', 'citation_markers': 'removed for relevancy and coverage'}
- reused scores: 0
- reused unusable: 0
- date: 2026-12-26
- revision: f0f8628
- evaluation: real judge (provider API)
- endpoint: provider
- judge requests made: 159
- judge tokens: {'input': 122349, 'output': 17673}

## Judged metrics

| metric | mean | scored | cases |
|---|---|---|---|
| faithfulness | 0.96 | 30 | 31 |
| answer_relevancy | 0.63 | 31 | 31 |
| reference_coverage | 0.85 | 31 | 31 |

reference_coverage is reference answer coverage (Cobertura de la respuesta de referencia): the share of the claims of the approved reference found in the answer. It is not accuracy: it does not detect added or wrong statements.

## Abstentions (not in the means above)

follow-01
- faithfulness: 1.00 (1 of 1)
- answer_relevancy: 0.00 (1 of 1)
- reference_coverage: 0.00 (1 of 1)

## Per case

| case | kind | faithfulness | answer_relevancy | reference_coverage |
|---|---|---|---|---|
| ans-ia01 | answerable | 1.00 | 0.37 | 1.00 |
| ans-ia02 | answerable | 0.50 | 0.94 | 1.00 |
| ans-ia03 | answerable | 1.00 | 0.86 | 1.00 |
| ans-ia04 | answerable | 1.00 | 0.94 | 1.00 |
| ans-ia06 | answerable | 1.00 | 0.00 | 0.00 |
| ans-ia07 | answerable | 1.00 | 0.70 | 1.00 |
| ans-ia08 | answerable | 0.67 | 0.86 | 1.00 |
| ans-ia09 | answerable | 1.00 | 0.83 | 1.00 |
| ans-bd02 | answerable | 1.00 | 1.00 | 0.00 |
| ans-bd03 | answerable | 1.00 | 0.85 | 0.50 |
| ans-bd04 | answerable | 1.00 | 0.55 | 1.00 |
| ans-bd06 | answerable | 1.00 | 0.42 | 1.00 |
| ans-bd07 | answerable | 1.00 | 0.64 | 1.00 |
| ans-bd08 | answerable | 1.00 | 0.61 | 1.00 |
| ans-bd10 | answerable | 1.00 | 0.45 | 1.00 |
| ans-bd12 | answerable | 1.00 | 0.41 | 1.00 |
| ans-hi01 | answerable | 1.00 | 0.89 | 1.00 |
| ans-hi02 | answerable | 1.00 | 0.77 | 1.00 |
| ans-hi03 | answerable | 1.00 | 0.60 | 1.00 |
| ans-hi04 | answerable | - (UnusableOutputError) | 0.56 | 1.00 |
| ans-hi05 | answerable | 0.50 | 0.00 | 0.00 |
| ans-hi06 | answerable | 1.00 | 0.77 | 1.00 |
| ans-hi08 | answerable | 1.00 | 0.72 | 1.00 |
| ans-hi09 | answerable | 1.00 | 0.64 | 1.00 |
| follow-01 | follow_up | 1.00 | 0.00 | 0.00 |
| follow-02 | follow_up | 1.00 | 0.52 | 0.00 |
| follow-03 | follow_up | 1.00 | 0.18 | 1.00 |
| follow-04 | follow_up | 1.00 | 0.81 | 1.00 |
| follow-05 | follow_up | 1.00 | 0.68 | 1.00 |
| follow-06 | follow_up | 1.00 | 0.59 | 1.00 |
| follow-07 | follow_up | 1.00 | 0.79 | 1.00 |
| follow-08 | follow_up | 1.00 | 0.72 | 1.00 |

## Citation figures of the source report (no judge)

- answerable: {'fallback': 0.125, 'n': 24, 'supported': 0.875, 'unsupported': 0.041666666666666664, 'valid_marker': 0.875}
- follow_up: {'fallback': 0.125, 'n': 8, 'supported': 0.75, 'unsupported': 0.375, 'valid_marker': 0.875}
- trap: {'fallback': 0.0, 'n': 6, 'supported': 1.0, 'unsupported': 0.0, 'valid_marker': 1.0}

## Retrieval figures of the source report (no judge)

- answerable: {'hit1': 0.6888888888888889, 'hit3': 0.9333333333333333, 'hit5': 0.9333333333333333, 'mrr': 0.7925925925925925, 'n': 45, 'refused': 0.0, 'supported': 0.9333333333333333}
- follow_up: {'hit1': 0.375, 'hit3': 0.625, 'hit5': 0.75, 'mrr': 0.53125, 'n': 8, 'refused': 0.0, 'supported': 0.75}
- trap: {'hit1': 1.0, 'hit3': 1.0, 'hit5': 1.0, 'mrr': 1.0, 'n': 6, 'refused': 0.0, 'supported': 1.0}
- unanswerable: {'n': 10, 'unanswerable_passed': 0.6}

## Notes

- follow-03: the material covers this question only partly. The material answers with retrieval augmented generation but does not say that it searches by embeddings, so the reference does not claim it.
