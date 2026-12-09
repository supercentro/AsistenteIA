# Rollback check (isolated copies; no commit; nothing on `main` or in GitHub)

The unit of rollback is a control's **files plus its own tests**: the new tests assert that each control exists, so a revert pull request deletes the tests of the control together with its files (otherwise the required job `backend` would be red). Each control is removed alone from a copy of the worktree (line endings normalised); the 'tests removed with it' column lists what the revert pull request deletes and the tests deselected here; every other test, including the three required jobs, must pass; the removed control's own test must fail when kept, which proves the check is not vacuous. For SHA pinning the `ci.yml` and `test_ci_workflow.py` of `origin/main` are restored.

| Control rolled back | Tests removed with it (in `test_repository_security.py`) | Result of all other tests | Own test kept |
|---|---|---|---|
| SHA pinning | `test_every_third_party_action_is_pinned_to_a_commit_with_a_version_comment[ci.yml] test_every_third_party_action_is_pinned_to_a_commit_with_a_version_comment[codeql.yml]` | 29 passed, 2 deselected in 1.87s  | 1 failed |
| Dependabot | `test_dependabot_is_declared_and_bounded` | 30 passed, 1 deselected in 1.90s  | 1 failed |
| CodeQL | `test_codeql_is_declared_with_least_privilege test_codeql_is_not_a_job_of_the_required_checks` | 27 passed, 2 deselected in 1.85s  | 1 failed |
| SECURITY.md | `test_security_policy_has_its_sections_and_no_personal_data` | 30 passed, 1 deselected in 2.04s  | 1 failed |
