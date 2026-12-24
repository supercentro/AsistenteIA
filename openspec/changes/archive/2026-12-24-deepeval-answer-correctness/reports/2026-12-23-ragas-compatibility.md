# Compatibility of the shared changes with RAGAS (2026-12-23)

No provider call. Same input (the 32 archived cases), same stand-in judge, `score.py full` run from the code of `main`
(4dad6e8) and from the change, in the RAGAS image with `--network none`.

| Check | Result |
|---|---|
| Requests planned and sent | 160 and 160 in both |
| JSON report | every field of `main` identical; two fields added, `errors` and `note` |
| Archived real run (`trace.json`) read by the new resume code | 96 final entries, 96 scores |
| Archived baseline compared with itself | 0 incompatible, 0 regressions, 96 judged |
| RAGAS `verify_offline.py` | all checks passed, only `127.0.0.1` |
| `test_judge_*` (includes the pins of `test_judge_profiles.py`) | 256 passed |

## Behaviour that differs, on failures only

The stand-in run above has no failure, so it does not exercise these (unit tests do):

- A request rejected with a non-retried status (for example 401, 403, 404) is lost to the provider: asked again on
  resume, not counted towards the stop for unusable results, and gates are not measured instead of failed
  (TD-118 (15)).
- The code label of a run now differs from that of earlier runs, so under the labelling rule of the guide an earlier
  run is not resumed. Comparing with it is unaffected.

Not checked: any behaviour against the real provider.
