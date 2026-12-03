# ARCHITECTURE.md

**Status: Approved**

## 1. Architecture style

Tactical uses a Modular Monolith. Avoid premature microservices, heavy DDD layers, and distributed infrastructure.

## 2. Request flow

The approved order is:

1. Route Handler receives the request.
2. Authentication verifies the session and active account.
3. Authorization verifies role and resource scope.
4. Pydantic validates request data.
5. Application Service executes the use case.
6. Domain Rules enforce business invariants.
7. Repository performs SQLite operations and transaction management.
8. After Commit, events are published through SSE.

Route Handlers remain thin and contain no business logic.

## 3. Main responsibilities

- **Route Handlers:** HTTP parsing, dependency wiring, response mapping.
- **Authentication:** session verification and account status.
- **Authorization:** role and resource-level access.
- **Pydantic:** input validation and schema boundaries.
- **Application Services:** one explicit use case per major business operation.
- **Domain Rules:** small, independent business rules without heavy DDD.
- **Repositories:** parameterized SQL and database access.
- **Simulator:** movement, reservations, ticks, and runtime coordination.
- **A*:** path calculation only.
- **SSE Publisher:** post-commit event delivery.

## 4. Transaction boundary

Every business mutation and its corresponding `order_events` entry occur in one SQLite transaction.

No SSE publication occurs before Commit. Do not perform `await` or network waits inside a SQLite transaction.

## 5. Simulator threading

FastAPI Lifespan manages one dedicated Simulator background thread. Simulator owns an independent SQLite connection. API requests use independent connections. Connections are never shared between threads.

Communication from Simulator Thread to the Event Loop must be thread-safe.

## 6. SQLite operational model

- WAL mode.
- Busy timeout.
- Short write transactions.
- In-process write coordination where needed.
- Parameterized SQL.
- No heavy ORM.
- One backend process/replica for the shared SQLite file.
- One Simulator instance.
- No multi-process Simulator execution.

## 7. Source of truth

SQLite is authoritative. React state, Canvas rendering, SSE buffers, and in-memory reservations are not independent durable sources of business truth.

Simulator owns runtime movement and reservations while running, but persists completed logical transitions to SQLite.

## 8. Failure boundaries

A transient isolated unit failure may stop only that unit if integrity is preserved. Global database integrity failures or uncertain Simulator state require stopping the Simulator safely.

## 9. Deployment constraints

One backend worker/replica with persistent SQLite storage. Simulator does not auto-start after restart. See `DEPLOYMENT.md`.
