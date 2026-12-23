# RAG evaluation (retrieval)

All documents, questions and users of this run are **fictitious**.

> **The model of this run is the fake one: it writes no citation markers and its
> answers mean nothing. This report proves the count of calls and the mechanics;
> it is not a baseline.**

- Golden set version: v0.2-draft
- Golden set digest: 568aef76a3d0da4b99e27698ba4cb71077f94b9fda427576f58cc727cf924c3d
- Stored preference: none
- Code revision: de8f60a-dirty
- Date: 2026-12-21
- Embedder: local
- Model: fake
- Configured defaults: top-k 5, threshold 0.3
- Cases: 76; model calls made: 0

## Retrieval and refusal

### Self-contained questions

| top-k | threshold | default | n | Hit@1 | Hit@3 | Hit@5 | MRR | refused |
|---|---|---|---|---|---|---|---|---|
| 3 | 0.2 |  | 45 | 69% | 93% | 93% | 0.793 | 0% |
| 3 | 0.3 |  | 45 | 69% | 93% | 93% | 0.793 | 0% |
| 3 | 0.4 |  | 45 | 67% | 87% | 87% | 0.756 | 4% |
| 3 | 0.5 |  | 45 | 51% | 60% | 60% | 0.548 | 27% |
| 5 | 0.2 |  | 45 | 69% | 93% | 93% | 0.793 | 0% |
| 5 | 0.3 | yes | 45 | 69% | 93% | 93% | 0.793 | 0% |
| 5 | 0.4 |  | 45 | 67% | 87% | 87% | 0.756 | 4% |
| 5 | 0.5 |  | 45 | 51% | 60% | 60% | 0.548 | 27% |
| 8 | 0.2 |  | 45 | 69% | 93% | 93% | 0.796 | 0% |
| 8 | 0.3 |  | 45 | 69% | 93% | 93% | 0.796 | 0% |
| 8 | 0.4 |  | 45 | 67% | 87% | 87% | 0.759 | 4% |
| 8 | 0.5 |  | 45 | 51% | 60% | 60% | 0.548 | 27% |

### Follow-ups (retrieval ignores the conversation)

| top-k | threshold | default | n | Hit@1 | Hit@3 | Hit@5 | MRR | refused |
|---|---|---|---|---|---|---|---|---|
| 3 | 0.2 |  | 8 | 38% | 62% | 62% | 0.500 | 0% |
| 3 | 0.3 |  | 8 | 38% | 62% | 62% | 0.500 | 0% |
| 3 | 0.4 |  | 8 | 25% | 38% | 38% | 0.312 | 38% |
| 3 | 0.5 |  | 8 | 12% | 12% | 12% | 0.125 | 75% |
| 5 | 0.2 |  | 8 | 38% | 62% | 88% | 0.556 | 0% |
| 5 | 0.3 | yes | 8 | 38% | 62% | 75% | 0.531 | 0% |
| 5 | 0.4 |  | 8 | 25% | 38% | 50% | 0.344 | 38% |
| 5 | 0.5 |  | 8 | 12% | 12% | 12% | 0.125 | 75% |
| 8 | 0.2 |  | 8 | 38% | 62% | 88% | 0.556 | 0% |
| 8 | 0.3 |  | 8 | 38% | 62% | 75% | 0.531 | 0% |
| 8 | 0.4 |  | 8 | 25% | 38% | 50% | 0.344 | 38% |
| 8 | 0.5 |  | 8 | 12% | 12% | 12% | 0.125 | 75% |

### Traps with expected sources

| top-k | threshold | default | n | Hit@1 | Hit@3 | Hit@5 | MRR | refused |
|---|---|---|---|---|---|---|---|---|
| 3 | 0.2 |  | 6 | 100% | 100% | 100% | 1.000 | 0% |
| 3 | 0.3 |  | 6 | 100% | 100% | 100% | 1.000 | 0% |
| 3 | 0.4 |  | 6 | 83% | 83% | 83% | 0.833 | 17% |
| 3 | 0.5 |  | 6 | 50% | 50% | 50% | 0.500 | 50% |
| 5 | 0.2 |  | 6 | 100% | 100% | 100% | 1.000 | 0% |
| 5 | 0.3 | yes | 6 | 100% | 100% | 100% | 1.000 | 0% |
| 5 | 0.4 |  | 6 | 83% | 83% | 83% | 0.833 | 17% |
| 5 | 0.5 |  | 6 | 50% | 50% | 50% | 0.500 | 50% |
| 8 | 0.2 |  | 6 | 100% | 100% | 100% | 1.000 | 0% |
| 8 | 0.3 |  | 6 | 100% | 100% | 100% | 1.000 | 0% |
| 8 | 0.4 |  | 6 | 83% | 83% | 83% | 0.833 | 17% |
| 8 | 0.5 |  | 6 | 50% | 50% | 50% | 0.500 | 50% |

### Unanswerable questions that pass the threshold

| top-k | threshold | default | n | passed |
|---|---|---|---|---|
| 3 | 0.2 |  | 10 | 70% |
| 3 | 0.3 |  | 10 | 60% |
| 3 | 0.4 |  | 10 | 40% |
| 3 | 0.5 |  | 10 | 10% |
| 5 | 0.2 |  | 10 | 70% |
| 5 | 0.3 | yes | 10 | 60% |
| 5 | 0.4 |  | 10 | 40% |
| 5 | 0.5 |  | 10 | 10% |
| 8 | 0.2 |  | 10 | 70% |
| 8 | 0.3 |  | 10 | 60% |
| 8 | 0.4 |  | 10 | 40% |
| 8 | 0.5 |  | 10 | 10% |

## Isolation

No case returned a chunk of another subject and every not enrolled student was denied.

## Latency and tokens

These figures vary between runs and are not quality metrics. `unknown`: no value.

| figure | cases | p50 | p95 | max |
|---|---|---|---|---|
| retrieval_ms | 73 | 1140.5 | 1426.1 | 2021 |
| generation_ms | 0 | unknown | unknown | unknown |
| input_tokens | 0 | unknown | unknown | unknown |
| output_tokens | 0 | unknown | unknown | unknown |
| reasoning_tokens | 0 | unknown | unknown | unknown |
