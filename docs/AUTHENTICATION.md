# AUTHENTICATION.md

**Status: Approved**

## 1. Model

Tactical uses server-side session authentication. It does not use JWT or a separate refresh-token system.

No public registration or customer authentication exists. Admin creates accounts.

## 2. Password hashing

Use `hashlib.scrypt` with:
- a cryptographically random, unique salt per password;
- documented and configurable `n`, `r`, `p`, and derived-key length;
- parameters selected through measurement on the target runtime;
- constant-time comparison of derived values;
- stored salt and parameters alongside the derived hash in the password-hash representation.

Password limits: minimum 12, maximum 128 characters. Reject empty values and do not silently truncate or mutate passwords.

When Scrypt parameters are upgraded, verify with the stored parameters and rehash with current parameters after successful authentication where appropriate.

## 3. Login

`POST /api/v1/auth/login`

Flow:
1. Validate request shape and limits.
2. Apply login rate limit: 5 attempts / 15 minutes / IP.
3. Normalize email consistently.
4. Look up account and check active status.
5. Verify password.
6. Generate a cryptographically secure random session token (at least 32 random bytes).
7. Store only a hash of the token in `sessions`.
8. Set the raw token in an HttpOnly Cookie.
9. Return public user data only.

Failed login returns a generic 401 response that does not reveal whether an email exists. No session is created.

SHA-256 is suitable for hashing a high-entropy random session token; it is not suitable for password hashing.

## 4. Cookie

| Attribute | Policy |
|---|---|
| HttpOnly | true |
| Secure | true in production; false only for local HTTP development |
| SameSite | Lax |
| Path | `/` |
| Domain | unset |
| Max-Age | 7 days |

Logout and revocation clear the cookie using matching cookie attributes.

## 5. Sessions

Default lifetime: 7 days, represented in UTC.

Sliding expiration may renew a session near expiry. Renewal rotates the token:
- validate old session and active account;
- create new random token;
- persist new token hash;
- revoke old token/session atomically;
- send new cookie only after successful commit.

Concurrent rotation must not leave both old and new tokens valid.

Logout revokes the current session and clears the cookie. It does not cancel operational work or release a Unit automatically.

## 6. Account disablement and password change

Every protected request checks both session validity and `users.is_active`.

Disabling an account prevents use of existing sessions and creation of new sessions. Sessions need not be physically deleted. Reactivation does not restore old sessions; the user must log in again.

Changing a password must update the password hash and revoke all sessions in one transaction. No change-password endpoint is currently defined in `API.md`; adding one requires a separately reviewed API contract.

## 7. CSRF and Origin

SameSite=Lax is defense in depth, not the only CSRF control.

Every state-changing browser request must pass Origin verification against configured trusted origins. Untrusted origins are rejected. Missing Origin is not automatically trusted; browser mutation requests without Origin are rejected under the default policy. Any non-browser exception must be explicitly scoped and documented.

SSE connection establishment also validates Origin. CORS is not a substitute for CSRF protection.

## 8. Rate limits

- Login: 5 / 15 minutes / IP.
- Unit location: 1 / second / unit.
- Authenticated API: 120 / minute / user.
- Business operations: 30 / minute / user.
- SSE: 2 simultaneous connections / user.

Return 429 and `Retry-After` when applicable. Trust forwarded IP headers only from a configured trusted proxy.

## 9. Session validity during operations

A Unit session expiring during movement closes SSE, stops movement, invalidates the path, safely releases the target reservation, retains the last completed logical position, marks the unit Offline, and retains the assignment.

During `in_progress`, the Unit remains Busy and assigned, becomes Offline, and is not automatically cancelled.

Dispatcher/Admin session expiry does not stop Simulator.

## 10. Secrets and logs

Never log passwords, password hashes, raw tokens, cookies, Authorization headers, or full authentication payloads. Never put session tokens in JSON, localStorage, URLs, or analytics.

## 11. Tests

Test password hashing and rehash, generic login failures, disabled accounts, cookie flags, expiry, rotation, revocation, logout, password-change revocation, CSRF/Origin, rate limits, SSE closure, and session expiry during movement/work.
