# CHANGELOG.md

All entries describe documentation/design status, not implementation releases.

## 2026-12-09

### F3 documentation correction

- Updated `README.md` to describe the repository as containing the approved design documentation and the implemented Stage 1 backend foundation.
- Updated `docs/DEVELOPMENT_SETUP.md` to document current backend dependencies, local validation commands, `TACTICAL_*` settings, and the implemented CI checks.
- Updated `docs/DOCUMENTATION_INDEX.md` to reflect the expanded development setup description.

These documentation updates also describe the Stage 1 health endpoint contracts (`/health/live` and `/health/ready`) introduced by the backend foundation.

## 2026-12-03

### Approved design baseline
- PROJECT_OVERVIEW.md
- BUSINESS_RULES.md
- RBAC.md
- ARCHITECTURE.md
- DATABASE.md
- API.md
- AUTHENTICATION.md
- SSE.md
- SIMULATOR.md
- PATHFINDING.md
- FRONTEND.md
- SECURITY.md
- DEPLOYMENT.md
- TESTING.md

The six remaining design documents were finalized against the already approved product, business, architecture, database, API, authentication, and SSE contracts. Provider selection and numeric performance/capacity budgets remain intentionally deferred pending hosting review and measurement.

### Package documents
- README.md
- DOCUMENTATION_INDEX.md
- CHANGELOG.md
- CONTRIBUTING.md

No source-code implementation, deployment, migration, or project-file modification is represented by this changelog.
