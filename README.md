# Tactical MVP

[![CI](https://github.com/010555/tactical/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/010555/tactical/actions/workflows/ci.yml)

**Field Operations Management Platform**

Tactical is a web-based field operations platform for creating and managing operational requests, assigning units, and monitoring execution on a tactical grid in near real time.

## Project status

This repository contains the approved design documentation and the implemented
Stage 1 backend foundation.

- **Approved design baseline:** `docs/PROJECT_OVERVIEW.md`, `docs/BUSINESS_RULES.md`, `docs/RBAC.md`, `docs/ARCHITECTURE.md`, `docs/DATABASE.md`, `docs/API.md`, `docs/AUTHENTICATION.md`, `docs/SSE.md`, `docs/SIMULATOR.md`, `docs/PATHFINDING.md`, `docs/FRONTEND.md`, `docs/SECURITY.md`, `docs/DEPLOYMENT.md`, `docs/TESTING.md`.
- **Package/navigation documents:** `docs/DOCUMENTATION_INDEX.md`, `docs/CHANGELOG.md`, `CONTRIBUTING.md`.

**Implemented in Stage 1:**

- FastAPI application factory.
- `GET /health/live` and `GET /health/ready`.
- Validated `TACTICAL_*` settings.
- Centralized logging.
- SQLite readiness checks without database-content or schema modifications or migrations.
- Backend tests.

**Not yet implemented:**

- Business API endpoints.
- Authentication and RBAC.
- Business database schema and migrations.
- Frontend application.
- Simulator, SSE, and pathfinding.
- Deployment automation.

Design approval is not implementation authorization. Future implementation
requires explicit authorization for the relevant milestone.

## Product scope

- Admin and Dispatcher operate the platform through a desktop-oriented web interface.
- Unit users use a mobile-oriented web interface.
- The map is a static 64×64 grid.
- Units move on the grid using server-side simulation and custom A\* pathfinding.
- Live updates use Server-Sent Events (SSE).
- SQLite is the source of truth.

## Technology

The list below describes the target stack; only the Stage 1 backend foundation
is currently implemented.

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
