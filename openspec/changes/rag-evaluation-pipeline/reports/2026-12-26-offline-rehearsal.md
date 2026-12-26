# Offline rehearsal (tasks 5.1, 5.2)

- Date: 2026-12-26
- Change: rag-evaluation-pipeline
- Agent: Claude Code (claude-sonnet-5-6)

Fake generator, loopback stand-in for the judges, `--internal` network (no internet), no key, no ledger. Real
project images, none built or modified.

## Complete run

`python -m tests.evaluation.pipeline --rehearse --run-dir <dir>`: exit 0, every stage `done`, 237 requests
against the stand-ins. 32 cases per engine, 0 absent. Verdict `not_comparable` on both (a stand-in result is
another series than the shipped references). About 8 minutes of retrieval and answers, then export and judges.

## Cuts, forced kill and resume

| step | what was done | observed |
|---|---|---|
| 1 | answers cut after 10 | partial, 12 requests (10 answered, 2 failures stop the harness), no judge started |
| 2 | resume, RAGAS cut after 40 | 10 answers reused, 35 asked; RAGAS failed, DeepEval finished |
| 3 | resume, `taskkill /F /T` of the pipeline while RAGAS ran | the RAGAS container, the database and the network stayed running |
| 4 | leftovers removed by name, resume | exit 0; RAGAS asked 113 after the 46 of step 2; 32 cases per engine, no score missing |

A first attempt of this scenario was stopped by the machine for lack of memory seconds after starting; it left
its two containers and network running, removed by name.

## Limit found

A forced kill leaves the stage container running; in a real run it could keep sending up to its cap (already
reserved as spent). Documented in `docs/development_guide.md` and TD-122.

## Other resources

`docker ps -a`, `network ls` and `volume ls` before step 1 of the first run and after the last one are
identical (diff empty).

## Not covered

- No request reached the provider: real latency, quota errors and model variation are not exercised.

## After the review fixes

Rehearsed again in real containers with the fixed orchestrator: answers cut after 10 (partial, 12 requests),
then resume to `complete` (227 requests, no problem recorded). The forced kill was not repeated: that part did
not change. Only the reading of the image id changed afterwards (a warning on stderr is ignored), covered by a
unit test and not rehearsed.
