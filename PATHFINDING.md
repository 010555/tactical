# PATHFINDING.md

**Status: Approved — Design Baseline**  
**Authority:** `SIMULATOR.md`, `ARCHITECTURE.md`

## 1. Responsibility boundary

Custom A* calculates candidate routes on the static 64×64 grid. It does not move units, reserve cells, persist positions, change order/unit business state, decide assignment, or publish SSE. The Simulator owns eligibility, path acceptance, reservations, movement, arrival, and recovery.

## 2. Grid contract

- Dimensions: 64 columns × 64 rows.
- Coordinates are integer `x` and `y`, each in `[0, 63]`.
- `road` and `grass` are walkable.
- `building` and `obstacle` are non-walkable.
- Walkability is derived from cell type; it is not an independent mutable property.
- The map is immutable while Simulator is running.
- Each map revision has a version/hash. A mismatch blocks Simulator start.
- A map edit creates a new version. No live mutation and no automatic coordinate/destination migration are allowed.

## 3. Algorithm and determinism

Use A* with four-directional neighbors, Manhattan heuristic, uniform edge cost 1, deterministic tie-breaking, and shortest-path objective. Diagonal movement is prohibited. The implementation must return a shortest valid path when one exists within configured resource limits.

## 4. Result contract

The algorithm returns one explicit result:
- `success`: complete path from start through destination;
- `no_path`: no route exists under the supplied map/constraints;
- `invalid_input`: malformed or invalid coordinates/map inputs.

Execution timeout, memory/resource limit, and internal algorithm failures are distinct errors; never convert them to `no_path`.

If start equals destination, return `success` with a one-cell path. No movement or reservation is needed; Simulator records arrival once. Never return a partial path as executable.

## 5. Input validation

Validate integer coordinates (no silent truncation/coercion), finite numeric values, bounds `[0,63]`, walkable start and destination, exact map dimensions, and recognized cell types. Reject fractional, NaN, infinite, out-of-bounds, blocked-endpoint, or malformed-map inputs explicitly.

## 6. Candidate path validation

Before accepting any result, Simulator independently verifies:
1. First cell equals the unit's current completed logical position.
2. Last cell equals the current destination.
3. Every coordinate is in bounds and walkable.
4. Every consecutive pair is four-neighbor adjacent.
5. No duplicate cells or discontinuities occur.
6. No target cell is currently blocked or reserved by another unit.

A* output is untrusted until this validation and the current-state/version checks pass.

## 7. Resource limits

Maximum accepted path length is 4096 cells. Each search has time and memory budgets. Exact numerical budgets are deferred to measurement on the target runtime. Exceeding a limit produces a Pathfinding Error, never `no_path`; partial output is discarded.

## 8. Request queue and scheduling

Use a bounded path-request queue and coalesce obsolete pending requests per unit. Priority order:
1. Invalidated paths that must be recalculated for safe continuation.
2. New movement requests.
3. Units waiting after `no_path` whose relevant conditions changed.
4. Round-Robin fairness within each category.

A full queue delays noncritical work and raises an Admin-visible warning; queue saturation alone does not stop the Simulator. Capacity and latency thresholds are measured configuration, not assumed guarantees.

## 9. Stale result rejection

Every request carries a monotonically changing `request_version`. Increment/invalidate it on meaningful changes to logical position, destination, assignment, unit state/eligibility/connection, relevant occupancy/reservations, or map version. On completion, Simulator rechecks request version and all relevant live state. Reject stale results and reschedule only when the unit remains eligible.

## 10. No Path behavior

`no_path` means safe waiting: preserve logical position and assignment, do not create a partial route, and do not repeat the same search every tick. Retry only after a meaningful change such as occupancy/reservation, destination, map version, or eligibility change. A temporarily blocked but valid destination is not automatically an algorithm defect.

## 11. Verification

Compare A* with BFS on generated maps to verify path validity and shortest-path length. Cover deterministic tie-breaking, four-direction movement, blocked endpoints, malformed maps, invalid coordinates, same-cell result, disconnected maps, maximum path length, resource-limit failures, stale results, queue saturation/coalescing, and reservation changes. Include property-style tests for every returned successful path.
