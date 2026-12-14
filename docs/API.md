# API.md

**Status: Approved**

## 1. Base path and conventions

Base path: `/api/v1`

Operational health endpoints (`GET /health/live`, `GET /health/ready`) are
outside the `/api/v1` versioned business API namespace. Their HTTP contract is
documented in Section 8.

JSON success envelope:

```json
{"success": true, "data": {}}
```

JSON error envelope:

```json
{
  "success": false,
  "error": {
    "code": "ORDER_NOT_ASSIGNABLE",
    "message": "This order cannot be assigned.",
    "details": null
  }
}
```

Timestamps use ISO 8601 UTC. List endpoints use cursor pagination, default 20 and maximum 100.

## 2. Authentication

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/auth/login` | Create session |
| POST | `/auth/logout` | Revoke current session |
| GET | `/auth/me` | Current authenticated user |

Session token is delivered only as an HttpOnly Cookie, never in JSON.

No public registration endpoint.

## 3. Users (Admin)

- `GET /users`
- `POST /users`
- `GET /users/:id`
- `PATCH /users/:id`
- `PATCH /users/:id/role`
- `PATCH /users/:id/status`

## 4. Orders (Admin/Dispatcher; Unit scoped reads/actions)

- `GET /orders`
- `POST /orders`
- `GET /orders/:id`
- `PATCH /orders/:id`
- `POST /orders/:id/assign`
- `POST /orders/:id/reassign`
- `POST /orders/:id/cancel`

Ordinary PATCH must not permit direct changes to protected state or `assigned_unit_id`.

## 5. Unit endpoints

- `GET /units`
- `GET /units/me`
- `POST /units/me/location`
- `POST /units/me/assignments/:orderId/accept`
- `POST /units/me/assignments/:orderId/reject`
- `POST /units/me/orders/:orderId/start`
- `POST /units/me/orders/:orderId/complete`
- `POST /units/me/orders/:orderId/help`

Unit identity is derived from the authenticated session.

## 6. Cancellation requests

- `POST /orders/:id/cancellation-requests`
- `POST /orders/:id/cancellation-requests/decision`

Dispatcher records the customer's request; Dispatcher/Admin decides according to role rules.

## 7. Live and Simulator

- `GET /stream`
- `POST /sim/start`
- `POST /sim/stop`
- `GET /sim/status`

Simulator control is Admin-only.

## 8. Operational health endpoints

These endpoints are currently unauthenticated operational endpoints outside the
`/api/v1` business namespace. They are intended for process supervision and
deployment checks, not for business clients.

### `GET /health/live`

Reports process liveness without accessing the database. Returns `200` while the
process is running.

```json
{"success": true, "data": {"status": "ok"}}
```

### `GET /health/ready`

Reports readiness when the database is accessible and the `schema_migrations`
tracking table passes the current structural checks, including non-empty records
and contiguous migration versions. It does not verify migration files or compare
their checksums against the database. Readiness does not create the database,
run migrations, or modify schema or data.

Ready (`200`):

```json
{"success": true, "data": {"status": "ready"}}
```

Not ready (`503`):

```json
{
  "success": false,
  "error": {
    "code": "NOT_READY",
    "message": "Service is not ready.",
    "details": null
  }
}
```

`NOT_READY` intentionally omits internal database details.

## 9. HTTP status codes

Supported common statuses: `200`, `201`, `204`, `400`, `401`, `403`, `404`, `409`, `422`, `429`, `500`. HTTP `503` is used specifically by `GET /health/ready` (Section 8); business API endpoints do not generally return `503`.

Use 404 to conceal resources outside a user's scope where specified by RBAC. Use 409 for valid requests conflicting with current business state. Use 422 for schema/semantic validation as defined by the endpoint contract.

## 10. Security and validation

- Authentication and authorization precede Pydantic validation and Application Service execution, consistent with `ARCHITECTURE.md`.
- Reject unknown fields in sensitive requests.
- Reject NaN and Infinity.
- Use parameterized SQL.
- Enforce input limits in `AUTHENTICATION.md` / `SECURITY.md`.
- CORS is not a substitute for CSRF protection.

## 11. Explicit exclusions

No Customer API, public registration, JWT response, refresh-token endpoint, or change-password endpoint is currently defined. If a change-password endpoint is later approved, update this contract explicitly before implementation.
