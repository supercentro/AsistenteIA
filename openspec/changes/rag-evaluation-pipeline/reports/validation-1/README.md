# validation-1 (2026-12-28, revision 4c95347)

Validation of the JSON schema format (task 11.6), run once with the owner's authorisation: 153 requests of a cap of 160 (136 planned, 17 retries); ledger 687 authorised, 680 spent. Not a measurement. Stored byte for byte; `SHA256SUMS` verifies it.

**Reading: `does not meet`. Owner decision: JSON schema is not adopted.**

| | tools (function call) | schema (`responseSchema`) |
|---|---|---|
| Usable attempts | 39 of 40 (1 lost) | 40 of 40 |
| Right verdicts | 47 of 49 | 52 of 54 |
| Right verdicts, common claims | 44 of 44 | 42 of 44 |
| Controls C1 and C2, non-committal | as expected | as expected |

Deciding faults of the schema format, each in both repetitions:

- `ans-ia02` faithfulness: it rejects «El agrupamiento o clustering busca estructuras ocultas en los datos.» (claim A4), which the function call accepts in the same words. No marking judgement is involved.
- `ans-bd03` faithfulness: it adds «El borrado en cascada es una funcionalidad de base de datos.» (marking judgement).
- `ans-bd03` relevancy: its generated question asks something else (marking judgement).

Incomplete (exit 1): one attempt of the function call, coverage of `ans-hi01`, second repetition, was lost to a provider `ServerError` after 3 requests. It does not change the reading.

**Marking.** Sheet marked without verdicts, format or score (`marks-proposed.json`); at the owner's request the marker then applied one criterion to the points it had flagged (a claim is present only if asserted; added if the source does not say it; same question if it asks about the same situation) and saved `marks.json` before opening the key (`marks.sha256`). One change: R1 of `ans-hi01` coverage (v05, v29) absent. It does not change the reading.

A small sample: it shows one case judged worse, not how often that happens.
