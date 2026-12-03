# SIMULATOR.md

**Status: Approved — Design Baseline**  
**Authority:** `ARCHITECTURE.md`, `BUSINESS_RULES.md`, `DATABASE.md`, `SSE.md`

## 1. Responsibility and invariants

The Simulator is the sole runtime owner of unit movement, movement progress, and cell reservations. A* calculates candidate paths only. SQLite is the source of truth for durable business state and each unit's last completed logical cell. The browser may interpolate visuals but cannot advance logical position or business state.

Core invariants:
- A unit never occupies or reserves a cell already reserved by another unit.
- The current logical cell remains authoritative until the next cell transition commits.
- A failed transaction never advances logical position, releases the previous cell, or publishes the transition.
- Simulator recovery never silently changes assignment, order status, or unit coordinates.

## 2. Lifecycle and ownership

FastAPI Lifespan owns one dedicated background thread and its lifecycle. States: `stopped`, `starting`, `running`, `stopping`, `error`. Admin controls are `POST /api/v1/sim/start`, `POST /api/v1/sim/stop`, and `GET /api/v1/sim/status`.

The Simulator starts stopped after every process restart. It must not auto-resume movement. Start performs reconciliation before accepting movement work. Stop prevents new movement work, safely terminates the loop, joins the thread, and closes its dedicated SQLite connection. Shutdown must not leave an unjoined Simulator thread.

Only one backend worker/replica and one Simulator may operate on the SQLite database file in this MVP.

## 3. Threading and SQLite

The Simulator owns one SQLite connection created and used by its thread. Each API request uses its own connection; connections are never shared across threads. Configure WAL, foreign-key enforcement, busy timeout, short transactions, and in-process write coordination. Do not `await`, perform network I/O, or wait on external services inside a SQLite transaction.

Cross-thread publication to the asyncio event loop must use a thread-safe handoff. Durable changes and their `order_events` records commit atomically. SSE publication occurs only after commit.

## 4. Tick scheduler

Target cadence is 20 ticks/second (50 ms). Use a monotonic clock; ticks must never overlap. Apply a delta-time cap and a bounded catch-up count. If the loop falls behind, discard excess accumulated time, record lag, and expose a warning to Admin. Never increase movement speed to catch up. The exact cap and tick budget are measurement-driven and are not asserted as performance guarantees here.

## 5. Tick responsibilities and ordering

Each tick follows this logical sequence:
1. Verify global Simulator state and required dependencies.
2. Evaluate unit eligibility and reconcile meaningful state changes.
3. Advance elapsed progress for active transitions using the common configured speed.
4. Identify transitions whose progress is complete.
5. Prepare candidate reservation releases without making cells available prematurely.
6. Process eligible new reservations using fair Round-Robin scheduling.
7. Revalidate paths, request versions, assignments, destinations, and reservations.
8. Persist completed logical cell transitions in short SQLite transactions.
9. Update in-memory reservation state only after the corresponding commit.
10. Publish completed location updates after commit.

A tick must not partially apply a logical transition. If an implementation batches multiple units, each committed unit transition remains independently atomic unless a separately approved transaction boundary says otherwise.

## 6. Movement and reservations

The map is a static 64×64 grid; movement is four-directional. All eligible units use one common measured speed, expressed in cells per second. All eligible units may move concurrently, coordinated by the Simulator.

For transition A→B:
- A remains the persisted logical position during interpolation.
- B is reserved before the unit begins entering it.
- No other unit may occupy or reserve B while that reservation is held.
- At transition completion, one transaction validates the reservation, writes B as the logical position, and records any arrival event due at B.
- Only after commit does B become the current cell and A become available.

If the transaction fails, retain A and its reservation, retain the target reservation state needed for safe retry or stop the affected unit, and publish no new location. Never assume a failed commit succeeded.

## 7. Fairness and contention

Reservation contention uses Round-Robin fairness. Do not use a permanent `unit.id` priority and do not steal a valid reservation. A unit waiting for an occupied cell is not, by itself, deadlocked. The Simulator must coordinate reservations so simultaneous movement cannot produce collisions.

## 8. Pathfinding integration

A* returns a candidate path or an explicit outcome. The Simulator independently validates the path: current logical start, exact destination, bounds, walkability, four-neighbor continuity, no duplicates, and no currently blocked/reserved target cells. A result is accepted only if its `request_version` and relevant current state remain valid.

`no_path` is a safe waiting state: retain position and assignment, do not execute a partial path, and do not repeat the same search every tick. Retry only after a meaningful state change. A* execution/resource errors are not `no_path` and follow error isolation rules.

A same-cell destination requires no movement and no reservation. The Simulator records `unit_arrived` exactly once for that destination.

## 9. Eligibility, heartbeat, and sessions

Movement requires a running Simulator, active account and valid session, eligible online connection, valid current assignment/order state, valid destination, and a valid path. Unit heartbeat is sent every 5 seconds; after 15 seconds without a valid heartbeat the unit is considered offline. Heartbeat does not itself change `work_status`, release an order, or create a durable event for every ping.

If a unit goes offline during movement, stop its movement, invalidate its path, release its in-flight target reservation safely, retain its last completed logical position and assignment, and do not cancel the order. On return, validate session/account/assignment/order/map/reservations and recalculate before movement resumes.

If the order is `in_progress`, the unit remains assigned and Busy while offline; no movement path is created. A returning unit resumes work only through the authorized UI/API flow. Session expiry or revocation closes SSE and prevents further commands; it must not silently cancel the business assignment.

## 10. Reassignment and destination changes

Reassignment during movement is one atomic business operation: stop the old unit's movement, invalidate its path, release its target reservation, retain its last completed logical cell, make it available, return the order to `assigned`, assign the new unit, and clear `accepted_at`. Record the reassignment in `order_events`. The new unit begins movement only after accepting the assignment.

A destination change invalidates the old path and in-flight target, retains the last completed logical cell, validates and commits the new destination and event atomically, and recalculates only if the unit is eligible and Simulator is running. If offline or stopped, defer path calculation. On failure, preserve the previous destination and reservation state. Destination changes are not allowed after `in_progress`, `done`, or `cancelled` as defined by the business contract.

## 11. Arrival

Arrival means the persisted logical position equals the exact destination cell; visual proximity is irrelevant. Record `unit_arrived` once in the transaction that completes arrival. Arrival does not change the order to `in_progress`; the Unit must explicitly start work. A destination change invalidates the previous arrival context; reaching the new destination creates a new arrival event.

## 12. Startup reconciliation

Before movement starts, reconcile map version/hash, unit coordinates, account/session status, connection status, assignments, active orders, destinations, paths, and reservation consistency. Restore only the last completed logical cell. Do not restore in-flight progress, resume old interpolation, or catch up elapsed wall-clock time. Recalculate eligible `en_route` paths after reconciliation. `in_progress` orders remain Busy and assigned without movement.

Failure policy:
- Invalid/out-of-bounds/non-walkable unit position: exclude that unit, preserve database coordinates, do not teleport/correct, report an actionable Admin error; healthy units may continue.
- Duplicate logical positions: stop affected units; do not choose a winner or relocate either unit.
- More than one active order for a unit: stop that unit; do not choose an order.
- Reservation inconsistency: stop affected units; do not auto-repair by stealing or releasing uncertain reservations.
- Map version/hash mismatch: do not start Simulator until the map and stored version are reconciled through an explicit controlled process.
- Orphaned `en_route` order: surface to Admin; do not auto-assign.

## 13. Deadlock detection and recovery

Use a Wait-for Graph. A directed cycle is a deadlock; ordinary waiting on an occupied cell is not. Evaluate on meaningful reservation/wait-state changes, not on every tick. Stop only units confidently identified as affected; if the affected scope cannot be determined safely, stop the whole Simulator.

Recovery requires revalidation of positions and reservations, invalidation of stale paths, fresh A* calculations, and fair rescheduling. Never teleport units, steal valid reservations, or change order state/assignment as an automatic recovery action. Log one incident and one recovery outcome per occurrence.

## 14. Failure isolation

An isolated unit error may stop that unit only when global and local integrity remain certain. A* exceptions are pathfinding errors, not `no_path`. A failed movement transaction must not partially advance a unit. A global SQLite integrity failure or uncertain global Simulator state stops the Simulator. Failure handling must preserve the last committed logical state.

## 15. SSE publication

Publish a location update after each completed logical cell transition by default, not on every simulation tick. Include the monotonically increasing `location_sequence`. Publish only after database commit and use the thread-safe event-loop handoff. Business events use durable `order_events` and SSE Replay; transient location updates are not inserted into `order_events`. See `SSE.md` for Snapshot, Replay, authorization, and slow-client rules.

## 16. Deferred measurements

Movement speed, tick delta cap, catch-up count, path queue capacity, timeout/memory budgets, and warning thresholds must be measured on the intended runtime and representative workload. Until measured, they are configuration decisions, not guaranteed capacity claims.

## 17. Verification

Tests must cover lifecycle and no-auto-start, one-thread ownership, tick non-overlap and lag behavior, atomic transitions, reservation fairness/collision prevention, stale path rejection, `no_path` waiting, same-cell arrival, offline/session behavior, reassignment/destination changes, startup reconciliation, invalid/duplicate positions, reservation conflicts, deadlock detection/recovery, SQLite failures, failure isolation, and post-commit SSE.
