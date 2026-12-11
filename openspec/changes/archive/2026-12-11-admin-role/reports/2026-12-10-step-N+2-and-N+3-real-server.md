# Step N+2 and N+3: real server and browser (2026-12-10)

Disposable stack on loopback ports 28000 and 25173: bootstrap, `db-migrate` to `0013`, accounts created with the command under the CLI database role, API under the application role. Destroyed afterwards. Run before the review fixes, which changed tests, documents and, in `app/models/user.py`, only comments (by inspection of the diff).

## curl per role

```
register with role admin: 201
role of the registered account: student
request                                        admin teacher student anonymous
GET /users/me                                  200 200 200 401
GET /subjects                                  403 200 200 401
GET /subjects/{id}                             403 200 404 401
GET /subjects/{id}/documents                   403 200 403 401
GET /subjects/{id}/enrollments                 403 200 403 401
GET /conversations                             403 403 200 401
admin POST /chat: 403
admin POST /subjects: 403
enroll the admin: 404
enrollments afterwards: []
```

## Playwright MCP

Administrator sign-in on the login screen: lands on `/admin` with the heading, the empty message and sign-out only; the only API calls were `POST /auth/login` and `GET /users/me`; no console error.

Playwright Test: `e2e/admin-home.mocked.spec.ts` in the mocked suite (47 passed).
