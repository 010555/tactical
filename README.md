# Tactical MVP

[![CI](https://github.com/010555/tactical/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/010555/tactical/actions/workflows/ci.yml)

**Field Operations Management Platform**

Tactical is a web-based field operations platform for creating and managing operational requests, assigning units, and monitoring execution on a tactical grid in near real time.

## Documentation status

This repository is a documentation package, not an implementation repository.

- **Approved design baseline:** `docs/PROJECT_OVERVIEW.md`, `docs/BUSINESS_RULES.md`, `docs/RBAC.md`, `docs/ARCHITECTURE.md`, `docs/DATABASE.md`, `docs/API.md`, `docs/AUTHENTICATION.md`, `docs/SSE.md`, `docs/SIMULATOR.md`, `docs/PATHFINDING.md`, `docs/FRONTEND.md`, `docs/SECURITY.md`, `docs/DEPLOYMENT.md`, `docs/TESTING.md`.
- **Package/navigation documents:** `docs/DOCUMENTATION_INDEX.md`, `docs/CHANGELOG.md`, `CONTRIBUTING.md`.

Approval of these documents is design approval only, not authorization to implement them. No source code, deployment, database migration, or project-file modification is authorized by this package.

## Product scope

- Admin and Dispatcher operate the platform through a desktop-oriented web interface.
- Unit users use a mobile-oriented web interface.
- The map is a static 64×64 grid.
- Units move on the grid using server-side simulation and custom A\* pathfinding.
- Live updates use Server-Sent Events (SSE).
- SQLite is the source of truth.

## Technology

- Backend: Python, FastAPI, Pydantic, `sqlite3`
- Frontend: React, TypeScript, Vite
- Database: SQLite
- Live updates: SSE
- Pathfinding: custom A\*
- Rendering: Canvas API
- Backend tests: pytest, Ruff
- Frontend/E2E: React tests, Playwright
- Package manager: pnpm for frontend

## Start here

Read `docs/DOCUMENTATION_INDEX.md`, then `docs/PROJECT_OVERVIEW.md`. The business and security contracts are in `docs/BUSINESS_RULES.md`, `docs/RBAC.md`, `docs/API.md`, and `docs/AUTHENTICATION.md`.

## Out of scope

No customer account or customer-facing app, native mobile app, real GPS, global maps, Redis, WebSockets, PostgreSQL, microservices, full event sourcing, offline-first architecture, or file uploads in this MVP.
