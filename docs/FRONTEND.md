# FRONTEND.md

**Status: Approved — Design Baseline**  
**Authority:** `PROJECT_OVERVIEW.md`, `API.md`, `AUTHENTICATION.md`, `SSE.md`, `SIMULATOR.md`

## 1. Stack and responsibility

Use React + TypeScript + Vite. The frontend presents operational state and sends user commands through the documented API. It is not a source of truth for permissions, order transitions, unit position, arrival, or simulation state.

Admin and Dispatcher use a desktop-oriented operations interface. Unit uses a mobile-oriented responsive web interface. This is a web MVP: no native mobile or desktop application.

## 2. Application organization

Organize by shared core and feature modules without unnecessary abstraction:
- `core`: bootstrap, routing, API client, authentication/session state, shared error handling;
- `features`: authentication, dashboard, orders, units, map, and Simulator controls;
- `shared`: reusable UI components and utilities.

Keep API transport and session concerns separate from feature screens. Feature modules should call use-case-oriented API functions rather than duplicating raw request logic.

## 3. Authentication and authorization UX

Use the server-managed HttpOnly session cookie. Never store session tokens in localStorage, sessionStorage, JavaScript state, URLs, or logs. On startup, call `GET /api/v1/auth/me` to establish the current user. On 401, clear local authenticated UI state and return to login. Logout calls the server endpoint and clears local state.

Role-aware navigation and disabled controls are usability aids only. Every operation must still be authorized by the backend. Do not infer access from hidden buttons or client-side role values. Display 403/404 according to the API contract without leaking hidden resource details.

## 4. State ownership

Keep server-confirmed business data distinct from ephemeral UI state. Server state includes order status, assignment, unit work status, logical coordinates, and durable event cursor. UI state includes selection, viewport, zoom, panel state, and visual interpolation. Do not optimistically commit irreversible business transitions as if they were successful; reflect them after API confirmation or authoritative SSE update.

Represent connection freshness explicitly: connected, reconnecting, disconnected/stale, and error. Last-known state during disconnection must be visibly marked stale.

## 5. Operational map and Canvas

Use Canvas API with two conceptual layers: pre-rendered static map and dynamic units/paths/selection/overlays. Draw units in Canvas rather than creating one DOM element per unit. Use one `requestAnimationFrame` loop, avoid unnecessary redraws and per-frame allocations, and rebuild from authoritative source data after context restoration.

Keep essential controls and details outside Canvas in accessible DOM elements. Canvas is for visualization and selection, not the only way to perform business actions.

## 6. HiDPI and resize

Separate logical canvas dimensions from physical backing-store pixels. Scale by `devicePixelRatio` with a cap selected through measurement. Use ResizeObserver and batch resize work. Resizing must not change world coordinates, unit positions, or Simulator state.

## 7. Coordinates and navigation

Maintain explicit World, Canvas, and Screen coordinate transforms with independently testable conversion functions. Zoom with mouse wheel. Pan with middle mouse or Space+Drag. Constrain the viewport to map bounds and preserve a stable center on resize. UI gestures must never write world coordinates or trigger movement.

## 8. Selection and hit testing

- Click a cell to inspect it.
- Click a unit to select it.
- Click blank space to clear selection.
- Double-click has no business side effect.
- If one unit matches a hit test, select it; if multiple match, select the nearest with deterministic tie-break; an optional chooser may be shown when ambiguity remains.
- Selection itself never executes an API business operation.

## 9. Paths and visual movement

Show active accepted paths by default. Distinguish active paths from cancelled/old paths. Draw only paths confirmed by trusted server state. Visual interpolation is presentation only: never infer logical arrival, order transition, or persisted coordinates from visual proximity. If a large jump or invalid interpolation occurs, snap to the latest confirmed location without changing business state.

## 10. SSE client

Follow `SSE.md` exactly. On initial connection, apply the consistent Snapshot and its `lastEventId`. On reconnect, send the last applied durable business Event ID as `Last-Event-ID` and apply Replay; do not unnecessarily replace state with a fresh Snapshot. Track per-unit `location_sequence` independently from business Event ID. Ignore duplicate/older events and location updates. Request a fresh authoritative Snapshot when a detected sequence gap makes local location state unreliable.

Use exponential reconnect backoff with jitter and a bounded maximum. The server remains authoritative while the browser is disconnected. Do not attempt client-side catch-up simulation.

## 11. Browser lifecycle and Canvas failures

- Hidden tab: pause unnecessary drawing only; server Simulator continues.
- On return: reconcile through server Snapshot/SSE behavior; do not catch up visual frames.
- Context lost: pause drawing only; do not alter server state.
- Context restored: rebuild static map from its source and dynamic units from latest server-confirmed state.
- Disconnect: retain last confirmed view but mark it stale.

## 12. Accessibility, responsive behavior, and feedback

Provide keyboard-accessible controls for all essential actions outside Canvas. Support clear focus, labels, readable status text, and actionable errors. Show loading, empty, stale, disconnected, permission-denied, validation, and server-error states distinctly. Unit screens must work on mobile viewport sizes without requiring a native app.

## 13. Verification

Test auth bootstrap/logout/401, role-aware UX, API error handling, state ownership, Canvas transforms, HiDPI, resize, zoom/pan, hit testing, context loss/restoration, hidden-tab behavior, stale indicators, SSE Snapshot/Replay, duplicate suppression, location sequence handling, accessibility of essential actions, and responsive Unit workflows.
