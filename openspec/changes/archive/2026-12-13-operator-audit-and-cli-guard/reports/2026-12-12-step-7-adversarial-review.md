# PR-2: adversarial review (task 7.1)

Independent agent, read only (code reading; it ran no tests).

1. **FAIL**, 0 Blocker, 1 Major, 8 Minor. Major: `db-adopt` refused any database with the guard functions.
2. After the fixes, same reviewer: **PASS WITH GAPS**, 0 Blocker, 0 Major, 5 Minor.

| Minor left | Disposition |
|---|---|
| The CLI role can raise a token version to the maximum | recorded in TD-100; refusing any step but one changes approved decision 1: owner's decision |
| `db-grants` does not remove an `EXECUTE` grant of an unmanaged role (`db-verify` reports it) | accepted as is, same behaviour as table grants; owner may revisit |
| Rollback keeps the guards, undocumented | fixed (development guide, spec scenario) |
| Spec deltas lagged the code | fixed |
| Evidence pending | these reports |
