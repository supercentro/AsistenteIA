# user-authentication Specification

## MODIFIED Requirements

### Requirement: Login issues an expiring token
`POST /api/v1/auth/login` SHALL accept email (case-insensitive) and password and, for an account with role `teacher` or `student`, return 200 with `access_token`, `token_type` `bearer` and `expires_in` equal to the configured lifetime in seconds. For an account with role `admin` the response is the challenge defined by capability `admin-account-security`, and no access token.

#### Scenario: Successful login
- **WHEN** valid credentials of a teacher or a student are sent with the email in different letter case than registered
- **THEN** the response is 200 with a token whose lifetime matches `expires_in`

#### Scenario: Missing fields
- **WHEN** the email or password is missing
- **THEN** the response is 422

#### Scenario: Non-ASCII login email
- **WHEN** the email contains a non-ASCII character
- **THEN** the response is 422, never a server error

#### Scenario: An administrator does not receive a token from this operation
- **WHEN** valid credentials of an administrator are sent
- **THEN** the response contains no `access_token`

## ADDED Requirements

### Requirement: Tokens can be revoked
Every account SHALL have a token version, carried in each access token it is issued. A protected operation SHALL accept a token only if its version equals the account's current one, and the current one SHALL change on logout, on password reset, on factor reset, on disabling and on revocation by the operator. A token without a version SHALL be treated as version zero. Revocation SHALL take effect on the next request, in every process, and SHALL need no extra query per request.

#### Scenario: Logout revokes
- **WHEN** a user calls `POST /api/v1/auth/logout` with a valid token and then uses that token again
- **THEN** the logout answers 204 and the second use is 401 with the generic body

#### Scenario: Logout revokes every token of the account
- **WHEN** the same account holds two valid tokens and one of them logs out
- **THEN** both are refused afterwards

#### Scenario: Other accounts are not affected
- **WHEN** one user logs out
- **THEN** a token of any other account keeps working

#### Scenario: A new sign-in works after revocation
- **WHEN** a user signs in again after a logout
- **THEN** the new token is accepted

#### Scenario: Logout without a valid token
- **WHEN** the logout is called with no token, an expired token or an already revoked one
- **THEN** the response is 401 and nothing changes

#### Scenario: Tokens issued before the change
- **WHEN** a token without the version claim, issued before this change, is used for an account whose version is still zero
- **THEN** it is accepted until it expires, and after any revocation it is refused

### Requirement: Disabled accounts are refused everywhere
An account that is disabled SHALL be refused at login and by every protected operation with the same generic 401 as an unknown account, and its tokens SHALL not become valid again when the account is enabled.

#### Scenario: Login of a disabled account
- **WHEN** the correct credentials of a disabled account are sent
- **THEN** the response is the generic login 401 and the time taken does not reveal the state

#### Scenario: A token of a disabled account
- **WHEN** a token issued before the disabling is used
- **THEN** the response is 401

#### Scenario: Existing roles keep their behaviour
- **WHEN** a teacher or a student account that was never disabled signs in and uses protected operations
- **THEN** every response is the same as before this change

### Requirement: Revocation and disabling leave no sensitive trace
Logout, revocation and the refusal of a revoked or disabled account SHALL be logged with at most the account identifier and the result, never the token, the password or the email.

#### Scenario: Captured logs
- **WHEN** logout, a refused revoked token and a refused disabled account run with log capture
- **THEN** no captured line contains a token, a password, a hash or an email
