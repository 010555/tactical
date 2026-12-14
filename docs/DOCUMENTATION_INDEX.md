# DOCUMENTATION_INDEX.md

## Tactical MVP Documentation

### Product and business
- [README](../README.md) — package entry point and project summary.
- [Project Overview](PROJECT_OVERVIEW.md) — identity, scope, stack, users, exclusions.
- [Business Rules](BUSINESS_RULES.md) — request lifecycle, assignment, cancellation, arrival, heartbeat.
- [RBAC](RBAC.md) — roles and resource-level access.

### Backend and data
- [Architecture](ARCHITECTURE.md) — request flow, modular monolith, transactions, threading.
- [Database](DATABASE.md) — five tables, constraints, transactions, migrations.
- [API](API.md) — endpoints, envelopes, status codes, validation boundaries.
- [Authentication](AUTHENTICATION.md) — passwords, sessions, cookies, CSRF, revocation.
- [SSE](SSE.md) — Snapshot, Replay, events, location updates, slow clients.
- [Simulator](SIMULATOR.md) — movement engine, ticks, reservations, recovery.
- [Pathfinding](PATHFINDING.md) — grid, A*, validation, queue, limits.

### Client, security, operations
- [Frontend](FRONTEND.md) — React, Canvas, UI state, SSE client.
- [Security](SECURITY.md) — threat controls, validation, logging, headers.
- [Deployment](DEPLOYMENT.md) — runtime, SQLite, release, backup, rollback.
- [Testing](TESTING.md) — unit, integration, E2E, failure tests.

### Development
- [Development Setup](DEVELOPMENT_SETUP.md) — pinned toolchain, local environment, backend dependencies and setup, backend environment variables, local validation commands, SQLite and Git policy.

### Governance
- [Changelog](CHANGELOG.md) — documentation change history.
- [Contributing](../CONTRIBUTING.md) — review and change rules.

## Approval ledger

### Approved design baseline
1. PROJECT_OVERVIEW.md
2. BUSINESS_RULES.md
3. RBAC.md
4. ARCHITECTURE.md
5. DATABASE.md
6. API.md
7. AUTHENTICATION.md
8. SSE.md
9. SIMULATOR.md
10. PATHFINDING.md
11. FRONTEND.md
12. SECURITY.md
13. DEPLOYMENT.md
14. TESTING.md

All fourteen documents define the agreed MVP design baseline. Approval is documentation/design approval only; it does not authorize source-code changes, migrations, deployment, or implementation. Numeric performance budgets and hosting-provider selection remain explicitly deferred where stated in the relevant documents.

`README.md`, `DOCUMENTATION_INDEX.md`, `CHANGELOG.md`, and `CONTRIBUTING.md` are package/navigation documents and do not independently authorize implementation.

## Cross-document authority

- Product scope: PROJECT_OVERVIEW.md
- Business transitions: BUSINESS_RULES.md
- Permissions: RBAC.md
- Component boundaries: ARCHITECTURE.md
- Persistence: DATABASE.md
- HTTP contract: API.md
- Session security: AUTHENTICATION.md
- Live delivery: SSE.md
- Movement runtime: SIMULATOR.md
- Route calculation: PATHFINDING.md
- Client behavior: FRONTEND.md
- Security controls: SECURITY.md
- Runtime/release: DEPLOYMENT.md
- Verification gates: TESTING.md

If a conflict is discovered, do not silently reinterpret an approved decision. Record the conflict and obtain explicit review.
