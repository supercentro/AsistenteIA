# Spec Delta

## MODIFIED Requirements

### Requirement: Authenticated profile
`GET /api/v1/users/me` SHALL return the caller's profile (`id`, `name`, `email`, `role`, `consent_version`, `consent_accepted_at`, `consent_withdrawn_at`).

#### Scenario: Own profile
- **WHEN** an authenticated user calls the endpoint
- **THEN** the response is 200 with that user's data only

#### Scenario: Unauthenticated
- **WHEN** no valid token is sent
- **THEN** the response is 401
