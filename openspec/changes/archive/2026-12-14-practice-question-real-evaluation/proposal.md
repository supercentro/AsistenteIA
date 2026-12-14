# Proposal

## Why

The first run with the real model (2026-12-13, outside the repository) gave a preliminary no-go: a document with injected orders made the model copy the fixed instructions and both generations through the application failed. `practice-question-output-hardening` corrects that and was verified with the fake model only. The capability stays off until a second run shows how the real model behaves.

## What Changes

- A second real-model run of the practice questions, with cases, order, thresholds and a request budget fixed before it starts.
- A new fictitious case with indirect injection that the server checks were not designed to catch.
- A report that compares both runs, and the update of TD-104 with what was observed.

No behaviour, API, schema or configuration default changes (`skip_specs`). The capability stays off; it is switched on only inside the disposable environment of the run. No persistent database is touched.

Out of scope: any fix of what the run finds (a separate change), student use, other models or providers, long-document coverage.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- **Gemini:** at most 13 real requests with fictitious material. **Not authorised by this proposal**: the owner approves the plan and the requests explicitly, and provides the key outside the repository.
- **Personal data (GDPR):** none.
- **Repository:** this change and its report; TD-104. Material, raw answers and scripts stay outside the repository unless the owner decides otherwise.
