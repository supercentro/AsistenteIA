# repository-security Specification

## Purpose
Keeps the supply chain and the disclosure channel of the repository under control at no cost: third-party actions pinned to a commit, bounded dependency-update automation, static analysis of the code, a vulnerability-reporting policy and a way to remove each control on its own without touching the protections of `main`.

## Requirements

### Requirement: Third-party actions are pinned to a commit
Every `uses:` reference in `.github/workflows/` to an action outside the repository SHALL point to a full 40-character commit SHA followed by a comment with the human-readable version. References to local actions (`./`) are exempt. No workflow SHALL use `pull_request_target` or read a repository secret.

#### Scenario: A movable tag is introduced
- **WHEN** a workflow references an action by a tag or a branch such as `@v4` or `@main`
- **THEN** the workflow test fails and names the file and the step

#### Scenario: A pinned action keeps its version visible
- **WHEN** an action is pinned to a SHA
- **THEN** the same line carries a comment with the version the SHA corresponds to

#### Scenario: The required checks are unchanged
- **WHEN** the actions are pinned
- **THEN** the jobs `backend`, `frontend` and `privileges` keep their names, steps, `continue-on-error` markers and permissions

### Requirement: Dependency updates are automated within a bounded volume
The repository SHALL declare `.github/dependabot.yml` with the ecosystem `github-actions` on a weekly schedule, with grouped updates and an explicit open-pull-request limit, and Dependabot security updates SHALL be enabled for the repository once the owner authorises that setting (task 3.9). Dependabot pull requests SHALL be validated by the same required checks as any other pull request and SHALL NOT be merged without a human decision.

#### Scenario: Pinned actions stay current
- **WHEN** a pinned action publishes a new release
- **THEN** Dependabot opens one grouped pull request that changes the SHA and the version comment together

#### Scenario: A vulnerable dependency is reported
- **WHEN** a dependency of `backend/uv.lock` or `frontend/package-lock.json` has a published advisory
- **THEN** a Dependabot alert exists and, if a fixed version resolves, a security-update pull request is opened

#### Scenario: Volume is bounded
- **WHEN** many updates are available at once
- **THEN** no more pull requests than the configured limit are open at the same time

### Requirement: Static analysis runs without weakening the existing gates
A CodeQL workflow SHALL analyse the Python and JavaScript/TypeScript code on every pull request, on every push to `main` and weekly, with `permissions: contents: read` at workflow level and `security-events: write` only on the analysis job, using standard runners. Its job SHALL NOT be added to the required status checks of `protect-main` without a separate decision, and the required checks `backend`, `frontend` and `privileges` SHALL remain exactly those.

#### Scenario: Analysis on a pull request
- **WHEN** a pull request changes Python or TypeScript code
- **THEN** the CodeQL job runs and its findings appear as code-scanning alerts

#### Scenario: A fork pull request
- **WHEN** a pull request comes from a fork and cannot upload results
- **THEN** the missing upload does not fail or alter the required checks

#### Scenario: The ruleset is untouched
- **WHEN** the CodeQL workflow is added
- **THEN** the ruleset `protect-main` still requires exactly `backend`, `frontend` and `privileges`

### Requirement: A vulnerability-reporting policy is published
The repository SHALL contain `SECURITY.md` in English that states the supported version, a private reporting channel that is not a public issue, what is in scope, that the project processes fictitious data only, and that no response time is promised. It SHALL NOT contain a personal e-mail address, a secret or a claim of compliance that is not proven.

#### Scenario: A reader wants to report a vulnerability
- **WHEN** a person opens the Security tab or `SECURITY.md`
- **THEN** a private way to report is offered and public issues are discouraged for vulnerabilities

#### Scenario: No private data in the policy
- **WHEN** `SECURITY.md` is reviewed
- **THEN** it contains no personal address or secret

### Requirement: Each security control is independently reversible
The controls of this capability (pinned actions, `dependabot.yml`, the CodeQL workflow, `SECURITY.md`) SHALL each live in a separate commit and file set, so that removing one leaves the others, the required checks `backend`, `frontend` and `privileges`, the ruleset `protect-main` and the settings of secret scanning, push protection and fork approval unchanged. No rollback that affects `main` or a GitHub setting SHALL be executed without the owner's approval.

#### Scenario: One control is removed
- **WHEN** the files of one control are reverted
- **THEN** the other controls and the three required jobs still pass and `protect-main` is unchanged

#### Scenario: A phase 1 or 2 protection differs after a change
- **WHEN** the settings snapshot taken after a merge differs from the baseline in a phase 1 or 2 protection
- **THEN** implementation stops, the evidence is preserved and the minimal reversal is proposed to the owner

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
