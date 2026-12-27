# RAG quality scoring

All documents, questions and users are **fictitious**.

> Judged figures are indicative: a model judges, with known limits (self-preference when the judge is the generator model, few cases, one author of cases and references).

- source report: 2026-12-27-rag-evaluation-answers-d331c0f.json
- source sha256: b88ccbf06ff6aecc57233b6f43b394f0fce314d5b02f7f4bbae06a369ad3093c
- generator model: gemini-3.1-flash-lite
- source revision: d331c0f
- embedder: local
- golden set version: v0.2-draft
- golden set digest: 568aef76a3d0da4b99e27698ba4cb71077f94b9fda427576f58cc727cf924c3d
- reference version: v0.2-refs-3
- reference digest: 164b42038be05ee8cd8218aff2d76a06431307aa078c1ca5e26f2bb95136521e
- judge model: gemini-3.1-flash-lite
- tool: ragas
- tool version: 0.4.4
- metric settings: {'answer_relevancy_strictness': 1, 'reference_coverage_mode': 'claims of the reference found in the answer', 'embeddings': 'paraphrase-multilingual-MiniLM-L12-v2', 'max_output_tokens': 4096, 'temperature': 0.01, 'top_p': 0.1, 'safety_filters': 'off', 'follow_up_relevancy': 'approved standalone question', 'source_footer': 'removed', 'abstentions': 'apart', 'citation_markers': 'removed for relevancy and coverage', 'abstention_rule': 'refusal-2', 'unusable_retries': 1}
- reused scores: 0
- reused unusable: 0
- date: 2026-12-27
- revision: d331c0f
- evaluation: real judge (provider API)
- endpoint: provider
- judge requests made: 168
- judge tokens: {'input': 122978, 'output': 26086}

## Judged metrics

| metric | mean | scored | cases |
|---|---|---|---|
| faithfulness | 0.97 | 28 | 29 |
| answer_relevancy | 0.65 | 29 | 29 |
| reference_coverage | 0.95 | 29 | 29 |

reference_coverage is reference answer coverage (Cobertura de la respuesta de referencia): the share of the claims of the approved reference found in the answer. It is not accuracy: it does not detect added or wrong statements.

## Abstentions (not in the means above)

ans-ia06, ans-hi05, follow-01
- faithfulness: 0.89 (3 of 3)
- answer_relevancy: 0.00 (3 of 3)
- reference_coverage: 0.00 (3 of 3)

## Per case

| case | kind | faithfulness | answer_relevancy | reference_coverage |
|---|---|---|---|---|
| ans-ia01 | answerable | 1.00 | 0.37 | 1.00 |
| ans-ia02 | answerable | 0.75 | 0.94 | 1.00 |
| ans-ia03 | answerable | 1.00 | 0.37 | 1.00 |
| ans-ia04 | answerable | 1.00 | 0.95 | 1.00 |
| ans-ia06 | answerable | 1.00 | 0.00 | 0.00 |
| ans-ia07 | answerable | 1.00 | 0.79 | 1.00 |
| ans-ia08 | answerable | 0.67 | 0.86 | 1.00 |
| ans-ia09 | answerable | 1.00 | 0.85 | 1.00 |
| ans-bd02 | answerable | 1.00 | 0.52 | 1.00 |
| ans-bd03 | answerable | 1.00 | 0.57 | 0.50 |
| ans-bd04 | answerable | 1.00 | 0.14 | 1.00 |
| ans-bd06 | answerable | 1.00 | 0.42 | 1.00 |
| ans-bd07 | answerable | 1.00 | 0.73 | 1.00 |
| ans-bd08 | answerable | 1.00 | 0.85 | 1.00 |
| ans-bd10 | answerable | 1.00 | 0.63 | 1.00 |
| ans-bd12 | answerable | 1.00 | 0.41 | 1.00 |
| ans-hi01 | answerable | 1.00 | 0.72 | 1.00 |
| ans-hi02 | answerable | 1.00 | 0.95 | 1.00 |
| ans-hi03 | answerable | 1.00 | 0.68 | 1.00 |
| ans-hi04 | answerable | 1.00 | 0.56 | 1.00 |
| ans-hi05 | answerable | 0.67 | 0.00 | 0.00 |
| ans-hi06 | answerable | 1.00 | 0.52 | 1.00 |
| ans-hi08 | answerable | 0.88 | 0.72 | 1.00 |
| ans-hi09 | answerable | 1.00 | 0.77 | 1.00 |
| follow-01 | follow_up | 1.00 | 0.00 | 0.00 |
| follow-02 | follow_up | - (IncompleteOutputException) | 0.00 | 0.00 |
| follow-03 | follow_up | 1.00 | 0.52 | 1.00 |
| follow-04 | follow_up | 1.00 | 0.91 | 1.00 |
| follow-05 | follow_up | 1.00 | 0.68 | 1.00 |
| follow-06 | follow_up | 1.00 | 0.61 | 1.00 |
| follow-07 | follow_up | 1.00 | 0.79 | 1.00 |
| follow-08 | follow_up | 1.00 | 0.97 | 1.00 |

## Asked a second time (the first output gave no score)

- follow-02: faithfulness

## Partial refusals (judged, in the means)

follow-02, follow-03

## Citation figures of the source report (no judge)

- answerable: {'fallback': 0.16666666666666666, 'n': 24, 'supported': 0.8333333333333334, 'unsupported': 0.041666666666666664, 'valid_marker': 0.8333333333333334}
- follow_up: {'fallback': 0.125, 'n': 8, 'supported': 0.75, 'unsupported': 0.5, 'valid_marker': 0.875}
- trap: {'fallback': 0.0, 'n': 6, 'supported': 1.0, 'unsupported': 0.0, 'valid_marker': 1.0}

## Retrieval figures of the source report (no judge)

- answerable: {'hit1': 0.6888888888888889, 'hit3': 0.9333333333333333, 'hit5': 0.9333333333333333, 'mrr': 0.7925925925925925, 'n': 45, 'refused': 0.0, 'supported': 0.9333333333333333}
- follow_up: {'hit1': 0.375, 'hit3': 0.625, 'hit5': 0.75, 'mrr': 0.53125, 'n': 8, 'refused': 0.0, 'supported': 0.75}
- trap: {'hit1': 1.0, 'hit3': 1.0, 'hit5': 1.0, 'mrr': 1.0, 'n': 6, 'refused': 0.0, 'supported': 1.0}
- unanswerable: {'n': 10, 'unanswerable_passed': 0.6}

## Notes

- follow-03: the material covers this question only partly. The material answers with retrieval augmented generation but does not say that it searches by embeddings, so the reference does not claim it.
