# SECURITY.md

**Status: Approved — Design Baseline**  
**Authority:** `AUTHENTICATION.md`, `RBAC.md`, `API.md`, `SSE.md`, `DATABASE.md`

## 1. Security objectives and trust boundaries

Protect credentials, sessions, customer contact details, operational requests, unit locations, event history, and administrative controls. Apply least privilege and resource-level authorization. Treat all client input, browser state, A* output, and data returned from external boundaries as untrusted until validated.

The backend is the security boundary. Frontend role checks and hidden controls are not authorization. SQLite is protected operational data and must not be exposed through static hosting or public paths.

## 2. Authentication and session security

Follow `AUTHENTICATION.md`:
- Passwords use `hashlib.scrypt` with unique salts and appropriate stored parameters.
- Generate high-entropy random session tokens; store only token hashes in SQLite.
- Deliver session tokens only through HttpOnly cookies; never through JSON, local/session storage, URLs, or logs.
- Session lifetime is 7 days with the approved renewal/rotation behavior.
- Logout revokes the session; password change revokes all sessions under the approved policy.
- Disabled accounts cannot use existing sessions or create new ones.
- Cookie: HttpOnly, SameSite=Lax, Path=/, no Domain; Secure=true in production and false only for local HTTP development.
- No JWT, refresh-token pair, public registration, or customer authentication in MVP.

## 3. Authorization and resource scope

Enforce role and resource scope server-side for every read and write, including nested resources, list filters, aggregates, dashboards, SSE Snapshot, Replay, and reconnects. Never trust user ID, role, unit ID, assignment, or ownership supplied by the client.

Apply the exact approved rules in `RBAC.md`: Admin authority, Dispatcher operational scope, and Unit access only to its current assignment/unit data. Reassignment transfers current operational access only after the transaction succeeds; historical association does not grant current access. Disabled accounts and revoked/expired sessions lose access immediately according to the session contract.

## 4. Request validation and SQL

Use Pydantic at the API boundary and Application Services for business invariants. Reject unknown fields on sensitive commands. Reject NaN/Infinity and malformed/fractional grid coordinates. Use parameterized SQL only. Do not allow ordinary order PATCH to set status or assigned unit directly; use dedicated business endpoints.

Input ceilings:

| Field | Limit |
|---|---:|
| name | 100 chars |
| email | 254 chars |
| password | 12–128 chars |
| customer_name | 120 chars |
| phone | 30 chars |
| description | 2,000 chars |
| reason | 500 chars |
| request body | 32 KB |
| page size | default 20, maximum 100 |
| grid coordinates | integer 0–63 |

Enforce constraints in both API validation and database constraints where appropriate. Do not rely on frontend validation.

## 5. CSRF, Origin, and CORS

Use SameSite=Lax as a defense-in-depth layer and verify `Origin` on every state-changing browser request. Reject an untrusted Origin. A missing Origin is not implicitly trusted: apply an explicit policy that permits only documented non-browser/operational clients with an independently authenticated and constrained path; otherwise reject. SSE connection establishment also validates Origin. CORS is not a substitute for CSRF protection.

## 6. Browser and transport security

Render untrusted values as text. Do not use `dangerouslySetInnerHTML` for untrusted content. Serve production traffic over HTTPS. Configure Content-Security-Policy (including `frame-ancestors`), X-Content-Type-Options, Referrer-Policy, and HSTS in production. Do not expose database files, backups, environment files, or secrets through static asset paths. Do not embed credentials in frontend bundles.

## 7. Rate limiting and abuse controls

Apply the approved limits:
- Login: 5 attempts / 15 minutes / IP.
- Unit location updates: 1 / second / unit.
- Authenticated API: 120 / minute / user.
- Business operations: 30 / minute / user.
- SSE: 2 simultaneous connections / user.

Return HTTP 429 with `Retry-After`. Trust forwarded client-IP headers only from explicitly configured trusted proxies. Rate limiting must not use untrusted user-supplied identity as its sole key.

## 8. SSE and live-data protection

Authenticate every stream and authorize the user for every included resource/event. Enforce Snapshot and Replay resource scope; do not leak prior assignments to a reassigned Unit. Close streams on session expiry/revocation or account disablement. Bound per-client buffers; slow clients must not cause unbounded memory growth or block other users. Business events are replayed from durable `order_events`; transient location events expose only currently authorized unit data. Follow `SSE.md` for ordering, snapshot consistency, and reconnect semantics.

## 9. Logging, errors, and observability

Use structured logs with Correlation ID and Error ID. Never log passwords, password hashes, raw session tokens, cookies, authorization headers, or secrets. Do not log customer phone numbers or complete request bodies by default. Redact sensitive metadata. Error responses must not expose stack traces, SQL details, filesystem paths, secrets, or internal implementation details. Operational errors should be actionable without revealing protected data.

## 10. Database, backups, and deployment

Protect SQLite and backups with restricted filesystem permissions and persistent private storage. Enforce foreign keys on every connection. Keep secrets outside Git and outside frontend bundles. Use HTTPS in production. Run one backend worker/replica against the SQLite file. Backups are sensitive data and require access controls and restore verification.

## 11. Operational integrity and file handling

Never automatically teleport invalid units, steal reservations, reassign orders, or mutate business state to recover from uncertain integrity. Stop the smallest confidently affected scope and surface an Admin error. No file upload is in MVP; do not add upload endpoints without a separately reviewed threat model and explicit scope approval.

## 12. Security verification

Test RBAC and resource scope/IDOR, nested-resource and aggregate filtering, session lifecycle and revocation, disabled accounts, CSRF/Origin policy, rate limits and trusted proxies, SQL injection resistance, validation boundaries, XSS-safe rendering, security headers, log redaction, SSE authorization/Replay, bounded slow-client behavior, and database/backup filesystem permissions.
