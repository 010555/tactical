# SSE.md

**Status: Approved**

## 1. Endpoint and purpose

`GET /api/v1/stream`

SSE delivers live updates. It is not a source of truth and does not execute business operations. SQLite remains authoritative.

## 2. Connection checks

Before streaming:
- validate Session Cookie and expiry/revocation;
- verify active account;
- verify Origin;
- derive role and resource scope from server-side identity;
- enforce at most two simultaneous SSE connections per user.

Do not accept tokens or identity in query parameters.

## 3. Snapshot

A new connection without a usable cursor receives a consistent Snapshot containing only authorized data.

Order fields:
- `id`, `reference`, `status`, `location`, `assignedUnitId`, `createdAt`

Unit fields:
- `id`, `label`, `workStatus`, `connectionStatus`, `location`, `lastSeenAt`

Snapshot and `lastEventId` must represent one consistent database view. Subscribe to notifications before reading the snapshot boundary so events committed during snapshot preparation are not lost.

If Snapshot preparation fails, do not announce readiness or send partial data. Close the attempt; client retries with exponential backoff.

## 4. Durable business events

Business events are stored in `order_events`. Their SSE ID is `order_events.id`.

Business mutation and event insertion commit in one SQLite transaction. Publish only after Commit. A publisher notification is a delivery hint; SQLite remains the recovery source.

Do not publish entire database rows. Send the minimum payload required by clients.

## 5. Replay

On reconnect, use `Last-Event-ID` and retrieve events with IDs greater than the cursor, in ascending order. Reapply current resource authorization to every event.

A cursor does not grant access. After reassignment, the old Unit cannot replay or receive events for the request.

Reconnect with a valid prior client state uses Replay rather than an unnecessary new Snapshot. A fresh client without trusted local state receives a Snapshot.

## 6. Temporary location updates

`unit_location_updated` is transient:
- not inserted into `order_events`;
- does not advance the business Event ID;
- carries `location_sequence`;
- latest completed logical location is stored in `units`.

Do not replay every intermediate location update. A new Snapshot supplies the latest location. Clients ignore duplicate or older sequences.

## 7. Ordering

Business events are ordered by Event ID. Location updates are ordered by per-unit `location_sequence`. Do not infer a shared total ordering between the two streams.

## 8. Heartbeat

Send an SSE comment heartbeat every 20–30 seconds. It is not a business event and does not change unit application heartbeat state.

Unit application heartbeat is separately defined as every 5 seconds; after 15 seconds without a valid heartbeat, the Unit is Offline.

## 9. Slow clients

No unbounded buffers. Coalesce/replace obsolete location updates. Never delete durable business events from SQLite to accommodate a slow client.

When a connection exceeds bounded buffer limits, close it cleanly. Client reconnects with its last applied business Event ID and replays from SQLite. A slow client must not degrade other connections or Simulator.

## 10. Session and authorization changes

Monitor session expiry/revocation, account disablement, and resource-scope changes during the connection. Close the stream when authorization is lost. After reassignment, the old Unit receives no further request data.

## 11. Thread safety

Simulator runs in its own background thread. It must hand notifications to the Event Loop through a thread-safe mechanism. Never access async connection objects directly from the Simulator thread. Never publish before Commit.

## 12. Tests

Test consistent Snapshot boundaries, event-during-snapshot races, Replay ordering, cursor validation, reassignment authorization, location sequence handling, slow clients, buffer bounds, heartbeat, session revocation, disabled accounts, and publisher failure recovery.
