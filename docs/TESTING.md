# TESTING.md

**Status: Approved — Design Baseline**  
**Authority:** all approved product, business, API, data, auth, SSE, Simulator, and pathfinding contracts.

## 1. Test strategy and quality gates

Use layered tests: pure unit tests, FastAPI integration tests, SQLite constraint/transaction tests, frontend component tests, Playwright end-to-end tests, security tests, and failure-injection tests. Tests verify invariants and observable behavior, not only status codes. Prefer deterministic fixtures, isolated temporary databases, controllable clocks, and explicit thread cleanup.

Backend tools: pytest and Ruff. Frontend tools: the selected React test tooling and Playwright for browser/E2E. CI must run backend checks, frontend tests/build, core Playwright coverage, and dependency/security checks. Fail security checks on Critical and High findings under the project policy. CI does not auto-deploy.

### Current CI security gate

The repository workflow currently provides these implemented checks:

- `Change Detection` classifies changed paths and fails closed on invalid classification data.
- `Workflow Security Checks` runs actionlint on every supported trigger; it is not gated by Change Detection.
- `Secret Scanning` runs Gitleaks on every supported trigger with full history and redacted output; it is independent of Change Detection.
- `CI Gate` is the single final status check. It requires `changes`, `workflow-security`, and `secret-scanning` to succeed. It allows `documentation` to be skipped only when Change Detection succeeded and both `documentation` and `all` outputs are `false`; if documentation was required, it must succeed.

Binary checks and severity checks are different:

- Actionlint and Gitleaks are binary pass/fail checks. Any reported finding or scanner execution failure fails the job.
- Critical/High blocking, Medium documented assessment, Low non-blocking handling, and unknown-severity fail-closed behavior apply when a severity-capable dependency or code scanner is introduced.
- Until such a scanner exists, there is no Medium Assessment artifact and no operational severity-rating evaluation in CI. Secret Scanning remains a separate binary control.

## 2. Backend and API

Test Pydantic validation, unknown-field rejection on sensitive commands, Application Service behavior, role/resource authorization, state-machine transitions, pagination limits/cursors, response envelopes, error codes/statuses, parameterized SQL, and protection against direct status/assignment changes through ordinary PATCH.

For every command, test success, invalid input, unauthorized scope, invalid transition, duplicate/concurrent attempt, and persistence failure where applicable.

## 3. Database and transaction integrity

Test foreign-key enforcement, unique email/reference/unit-user constraints, CHECK constraints, partial unique active-order-per-unit index, coordinate bounds, event immutability, and migration behavior. Verify every durable business mutation and its `order_events` record commit atomically. Inject failures before and during commit and verify rollback leaves no partial business change or event. Test concurrent writes, WAL behavior, busy timeout, and connection-per-thread/request ownership.

## 4. Authentication and security

Test Scrypt verification and unique salts, parameter handling/upgrades, generic login errors, disabled accounts, session expiry/rotation/revocation, logout, password-change session revocation, cookie flags, CSRF/Origin policy including missing Origin, trusted proxy handling, and rate limits. Verify no token/hash/cookie/password/phone/body leakage in logs. Test security headers, SQL injection resistance, XSS-safe rendering, request-size and field limits, and database/backup access controls.

## 5. RBAC and resource-level confidentiality

Test every role against every resource family and nested resource. Unit tests must prove access is limited to its own unit and current assignment, including list filters, dashboard aggregates, event history, Snapshot, and Replay. Test reassignment boundary: old Unit loses current access after successful commit; new Unit gains access only after commit/acceptance rules. Test disabled accounts and expired/revoked sessions across HTTP and SSE. Verify 404 hiding behavior where specified.

## 6. Pathfinding

Compare A* against BFS on generated maps for shortest-path length and path validity. Test deterministic tie-breaking, four-neighbor-only movement, blocked endpoints, invalid/fractional/non-finite/out-of-range coordinates, malformed maps, same-cell path, disconnected maps, maximum path length, time/memory-limit failures, partial-result discard, stale request versions, queue saturation/coalescing, and reservation changes. A resource failure must never be asserted as `no_path`.

## 7. Simulator

Test one dedicated thread and connection, lifecycle transitions, clean shutdown, no auto-start after restart, no overlapping ticks, monotonic timing, delta cap/catch-up behavior, and no movement speed-up under lag.

Test movement transaction atomicity, previous/target reservation lifecycle, no collisions, Round-Robin fairness, no reservation stealing, stale path rejection, `no_path` waiting, same-cell arrival, arrival exactly once, and post-commit publication. Test offline/online transitions, heartbeat thresholds, session expiry, reassignment while moving, destination changes, `in_progress` behavior, and failure isolation.

Startup/recovery tests cover map mismatch, invalid coordinates, duplicate positions, multiple active orders, orphaned en-route orders, reservation conflicts, no in-flight resume, no wall-clock catch-up, deadlock cycle detection versus ordinary waiting, safe affected-scope stop, and controlled recovery without automatic teleport/assignment/status changes.

## 8. SSE

Test authentication and Origin, consistent initial Snapshot plus `lastEventId`, snapshot/event race, Last-Event-ID Replay, event ordering, authorization for every included resource, reassignment access changes, transient location ordering by `location_sequence`, duplicate/old update rejection, heartbeat, reconnect/backoff client behavior, bounded slow-client buffers, connection limits, session expiry/revocation, disabled accounts, publisher failure, and thread-safe post-commit publication.

## 9. Frontend and Canvas

Test authentication bootstrap/logout/401, role-aware navigation as UX only, API errors, server-state versus UI-state separation, loading/empty/stale/disconnected states, and keyboard accessibility of essential actions. Test World/Canvas/Screen transforms, HiDPI scaling, resize stability, zoom/pan bounds, hit testing and deterministic ties, context loss/restoration, hidden-tab behavior, interpolation snap behavior, and responsive Unit screens.

Test SSE Snapshot/Replay integration, duplicate suppression, business Event ID versus location sequence handling, stale connection indicators, and no client-side inference of arrival or business state.

## 10. End-to-end workflows

Playwright core workflow:
1. Admin/Dispatcher logs in.
2. Create an order.
3. Assign a Unit.
4. Unit accepts.
5. Admin starts Simulator after reconciliation.
6. Simulator moves Unit and Unit reaches destination.
7. Unit explicitly starts work.
8. Unit completes the order.

Also cover reassignment during movement, rejection before acceptance, cancellation before/after acceptance and its decision flow, help request, offline recovery, session expiry, unauthorized resource access, and SSE reconnect/replay.

## 11. CI and release gate

The target GitHub Actions CI runs Python dependency installation, Ruff, backend tests, frontend dependency installation, frontend tests, Vite build, core Playwright tests, and dependency/security checks. CI fails on Critical and High security findings. The currently implemented subset is described in Section 1 under “Current CI security gate.” Deployment remains a separate explicit reviewed action; passing CI does not trigger deployment.

## 12. Performance and capacity verification

Measure SQLite write contention, transaction duration, Simulator tick duration/lag, movement throughput, A* queue latency and resource use, Snapshot size/time, SSE fan-out and slow-client behavior, memory, and Canvas frame/render behavior on representative hardware/workload. Numeric budgets, load targets, and hosting capacity are deliberately deferred until measurements exist. Record test environment and workload with every performance result.
