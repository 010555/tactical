# PROJECT_OVERVIEW.md

**Status: Approved**

## 1. Product identity

- **Name:** Tactical
- **Product category:** Field Operations Management Platform
- **Purpose:** Manage operational requests, assign field units, and monitor their execution in near real time.

Tactical is an operational management product, not a game. Its visual language may use a tactical grid and command-center presentation, but it must not copy Red Alert assets or imply that the product is a game.

## 2. Users and roles

The MVP has exactly three roles:

- **Admin:** manages users and system-level operations.
- **Dispatcher:** manages operational requests and unit assignments.
- **Unit:** receives and executes its currently assigned request.

There is no Customer role, customer account, or customer-facing interface. Customers communicate with the Dispatcher outside the platform; the Dispatcher creates and manages requests on their behalf.

## 3. Primary workflow

1. Dispatcher creates a request.
2. Dispatcher assigns an available Unit.
3. Unit accepts the assignment.
4. Unit travels toward the destination.
5. Unit starts work.
6. Unit completes the request.
7. The system preserves the operational history.

The product must support the complete workflow, including reassignment, cancellation, help requests, connection loss, and recovery.

## 4. Interfaces

- Admin and Dispatcher: desktop-oriented operations interface.
- Unit: mobile-oriented responsive web interface.
- Map: static 64×64 grid.
- Rendering: Canvas API for map and moving units.
- No native mobile or desktop application in MVP.

## 5. Approved technology stack

| Area | Technology |
|---|---|
| Backend | Python + FastAPI + Pydantic |
| Frontend | React + TypeScript + Vite |
| Database | SQLite via Python `sqlite3` |
| Live updates | Server-Sent Events |
| Pathfinding | Custom A* |
| Rendering | Canvas API |
| Backend tests | pytest + Ruff |
| Frontend/E2E | React tests + Playwright |
| Frontend package manager | pnpm |
| CI | GitHub Actions |

No heavy ORM is planned.

## 6. Architecture boundaries

The application is a Modular Monolith. Route handlers remain thin. Application Services coordinate use cases. Domain Rules are small and explicit. Repositories own database access. Simulator owns movement and reservations. A* computes paths only. SQLite remains the source of truth.

## 7. MVP exclusions

- Customer authentication or customer portal.
- Native mobile applications.
- Real GPS or real-world map providers.
- Redis, WebSockets, PostgreSQL, microservices.
- Full event sourcing.
- Offline-first operation.
- File uploads.
- Multiple backend replicas or multiple Simulator workers sharing the same SQLite database.

## 8. Delivery objective

The MVP should demonstrate a complete, reliable operational workflow and serve as a substantial portfolio case study. Performance thresholds that depend on hardware must be measured rather than invented.
