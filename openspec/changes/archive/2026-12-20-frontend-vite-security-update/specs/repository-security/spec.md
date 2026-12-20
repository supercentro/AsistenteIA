## ADDED Requirements

### Requirement: The locked frontend toolchain avoids known critical advisories
The frontend lock file SHALL NOT resolve `vite` to a version inside the range of a critical advisory that has a patched version, for the advisories recorded in the repository-security test (initially GHSA-p4f5-76q4-ffq7, range `>= 8.3.0, < 8.3.7`). A change that closes such an alert SHALL change only the affected package and what the lock file requires of it.

#### Scenario: The vulnerable version is locked
- **WHEN** `frontend/package-lock.json` resolves `vite` to 8.3.5
- **THEN** the repository-security test fails and names the advisory and the patched version

#### Scenario: The patched version is locked
- **WHEN** `frontend/package-lock.json` resolves `vite` to 8.3.7 or a later release outside every recorded range
- **THEN** the test passes and the frontend lint, type check, unit tests and production build still pass

#### Scenario: The operational stack is untouched
- **WHEN** the change is applied to the repository
- **THEN** no container of the owner's local stack is rebuilt or restarted by it; the owner decides when to rebuild
