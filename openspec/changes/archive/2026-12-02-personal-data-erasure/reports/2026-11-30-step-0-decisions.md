# Step 0: owner decisions (2026-11-30)

The owner approved E1, E2, E5, E6, E7, E8, E10 and E11 as recommended in `design.md`, **exclusively for
development with fictitious data**; authorised migration `0010` and the contract changes within the
scope of E1; asked to keep one change with two sequential Pull Requests (consent withdrawal, then
account deletion); and to leave the metric rules and their privacy risks as they are.

Conditional, not to be implemented without a further approval:

- **E3:** first an independent security review that justifies the minimum privilege, the protection
  against deleting other accounts and the atomicity.
- **E4:** evaluate stolen tokens and recommend about re-authentication, without changing the contract yet.
- **E9:** verify that removing the CLI privileges breaks no existing operation.

Not authorised in this step: persistent databases, infrastructure, secrets, skills, standards,
Gemini, Feature 5, RAG, commit, push, Pull Request, merge, deployment, archive, real students.
No code was implemented.

## Second decision (same day)

After the E3, E4 and E9 review the owner approved **B2** (instead of E2 option B), **E3**, **E4** and
**E9** as recommended in the last report: `DELETE` on `users` for the API role with its guards, the
table lock and account replacement capabilities included; the current password to delete an account
(contract change); removal of the three CLI grants. The owner authorised updating the artifacts and
incremental implementation, withdrawal first, keeping two Pull Requests, after an independent review
of the planning corrections not yet verified.

Unchanged limits: fictitious data and disposable databases only; no persistent database,
infrastructure or secret; Feature 5, RAG, skills and standards untouched; no activation with real
students; no commit, push, Pull Request, merge, deployment or archive without a later authorisation;
residual risks and debts stay open.
