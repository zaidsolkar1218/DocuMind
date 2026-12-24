# Phase 5 Authentication

Phase 5 adds secure account management and session handling.

## Implemented

- User registration with normalized email addresses.
- Argon2 password hashing through `pwdlib`.
- Login with short-lived JWT access tokens.
- Rotating refresh tokens stored as SHA-256 hashes.
- HTTP-only refresh-token cookies.
- Logout with refresh-token revocation.
- Protected `/auth/me` endpoint.
- Frontend login and registration experience.
- In-memory frontend access-token handling.
- Protected application routes.
- Account information rendered from the authenticated user.

## Session model

The browser receives an access token in the authentication response, but the frontend keeps it in memory and does not write it to localStorage. The refresh token is stored in an HTTP-only cookie scoped to the auth API path. Refresh requests rotate the stored refresh token and revoke the previous one.

Production deployments must set:

```text
SECURE_COOKIES=true
SECRET_KEY=<long-random-secret>
```

## Endpoints

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`
- `GET /api/v1/auth/me`

