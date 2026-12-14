# DEPLOYMENT.md

**Status: Approved — Design Baseline**  
**Authority:** `ARCHITECTURE.md`, `DATABASE.md`, `AUTHENTICATION.md`, `SSE.md`

## 1. Deployment topology

Deploy one FastAPI backend process/worker and one Simulator instance against one persistent SQLite database file. Do not run multiple backend workers/replicas or multiple Simulators against that file. The React/Vite frontend is built as static assets and served through the selected hosting arrangement. Production traffic uses HTTPS.

The reverse proxy/hosting layer must support long-lived SSE responses and must not buffer the event stream. Configure appropriate idle/read timeouts and forwarding of the session cookie. The selected topology must preserve same-origin or explicitly approved Origin/CSRF behavior.

## 2. Runtime and configuration

Runtime components: Python application compatible with pinned dependencies, FastAPI, SQLite on persistent storage, and static frontend assets. Pin runtime and dependency versions in the project. Keep development and production configuration separate. Secrets and environment-specific values remain outside Git and are never included in frontend bundles.

Production session cookies require `Secure=true`. Configure trusted proxy behavior explicitly; do not trust arbitrary forwarded headers.

## 3. Persistent database and migrations

SQLite must reside on persistent private storage, not an ephemeral filesystem. Enable foreign keys on every connection, WAL, busy timeout, and restricted file permissions. Run versioned migrations as a controlled release step before serving the new application version; never run migrations per request or concurrently from multiple workers.

The deployment must ensure the SQLite file and its WAL/SHM companion files remain on a storage arrangement compatible with SQLite locking semantics. Do not place the live database on an unsupported network filesystem.

## 4. Simulator startup policy

Simulator starts in `stopped` after every deployment or process restart. Deployment health checks must not start it. Admin explicitly starts it only after map/version and operational reconciliation. A restart never resumes in-flight movement or catches up elapsed time.

## 5. Health and readiness

Expose process liveness separately from database/application readiness. A stopped Simulator does not by itself make all API routes unready; report simulation state separately. Readiness must verify the database can be accessed and required schema/configuration is available. Do not report ready when migrations or essential dependencies are incomplete.

Readiness may create or update SQLite `-wal`/`-shm` coordination files while reading a WAL database. The database directory must be writable by the readiness process. Readiness must not create the database or modify its schema or data.

## 6. Backups and restore

Use SQLite-safe backup procedures rather than copying a live database file naively. Schedule backups according to the selected operational risk and hosting capabilities. Protect backups with the same access controls as production data. Periodically verify restoration in an isolated environment. Define retention and recovery objectives before production use; do not claim a recovery guarantee until tested.

## 7. CI and release controls

CI is separate from deployment. The target CI scope includes backend dependency setup, Ruff, backend tests, frontend dependency setup/tests, Vite production build, core Playwright tests, and dependency/security checks. CI success does not itself authorize deployment. No automatic deployment is enabled by this design baseline; deployment follows review and an explicit release action.

`CI Gate` is the intended single required CI status check. Branch protection must be configured separately to enforce it. It aggregates the currently implemented jobs and fails on required-job failure, cancellation, or unexpected skip. `Workflow Security Checks` and `Secret Scanning` run on every supported trigger. `Documentation Checks` may be skipped only when Change Detection succeeded and classified the change as not requiring documentation.

Security checks fail on Critical and High findings under the approved project policy. Actionlint and Gitleaks are currently binary pass/fail controls and do not emit vulnerability severity ratings. Severity-based enforcement and any Medium Assessment workflow remain deferred until a severity-capable dependency or code scanner is introduced.

## 8. Release procedure

1. Review the change and its migration/rollback impact.
2. Run and pass required CI checks.
3. Confirm a verified backup exists when database changes/data risk require it.
4. Apply versioned migrations once, using the controlled release process.
5. Deploy the backend and static frontend assets.
6. Verify liveness, readiness, database access, cookie security, and SSE streaming.
7. Confirm Simulator remains stopped.
8. Admin reviews reconciliation status and explicitly starts Simulator if safe.

## 9. Rollback

Rollback application artifacts through the release process. Do not assume reverse migrations are safe. If schema/data rollback is required, use a separately planned and verified procedure or restore a verified backup with an understood data-loss boundary. Reconcile map version, unit positions, assignments, and reservations before starting Simulator after rollback.

## 10. Hosting decisions deliberately deferred

The hosting provider, plan, disk size, region, resource limits, backup schedule/retention, recovery objectives, and numeric performance budgets are not fixed by this architecture document. Confirm them against provider support for persistent SQLite storage, one-worker operation, SSE streaming without buffering, HTTPS/cookies, backup/restore, and measured workload. Do not select a provider that cannot meet these constraints.
