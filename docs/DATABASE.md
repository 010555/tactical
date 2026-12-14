# DATABASE.md

**Status: Approved**

## 1. Database

SQLite accessed through Python `sqlite3`. No heavy ORM.

Enable foreign keys on every connection. Use WAL and a configured busy timeout. Keep transactions short.

## 2. Tables

The MVP uses five primary tables:

1. `users`
2. `units`
3. `orders`
4. `order_events`
5. `sessions`

## 3. users

Stores identity, role, account status, password hash, and timestamps.

Important constraints:
- unique email;
- role restricted to `admin`, `dispatcher`, `unit`;
- active/disabled account status;
- password hash only, never plaintext.

A Unit user is associated with one Unit record.

## 4. units

Stores:
- `id`
- `user_id` (unique)
- `name` or `label`
- `work_status`
- `connection_status`
- `last_seen_at`
- `location_x`
- `location_y`
- `location_sequence`
- timestamps

Coordinates are integers from 0 through 63. A Unit account maps to one unit.

The database stores the last completed logical position, not visual interpolation.

## 5. orders

Stores request identity and current state, including:
- `id`
- `reference`
- `customer_name`
- `customer_phone`
- `description`
- `location_x`
- `location_y`
- `status`
- `assigned_unit_id`
- `accepted_at`
- `created_by`
- `created_at`
- `updated_at`
- `completed_at`
- `cancelled_at`
- cancellation-request fields

Customer information is operational data entered by Dispatcher; it does not imply customer authentication.

## 6. order_events

Stores immutable business history:
- `id` (`INTEGER AUTOINCREMENT`)
- `order_id`
- `event_type`
- `actor_user_id`
- `unit_id`
- `previous_status`
- `new_status`
- `reason`
- `metadata`
- `created_at`

Events are append-only through the application. Do not UPDATE or DELETE historical events. Correct mistakes with a new event.

SQLite triggers may protect event immutability, but must not implement business transitions or publish SSE.

## 7. sessions

Stores session metadata and token hash, never the raw token. Fields include a session identifier, `user_id`, `token_hash`, creation/expiry/last-use timestamps, and revocation metadata as required by implementation.

## 8. Constraints and indexes

- Unique user email.
- Unique order reference.
- Unique `units.user_id`.
- Foreign key enforcement.
- CHECK constraints for roles, statuses, and coordinate bounds.
- Partial unique index preventing more than one active request per unit:

```sql
CREATE UNIQUE INDEX one_active_order_per_unit
ON orders(assigned_unit_id)
WHERE assigned_unit_id IS NOT NULL
  AND status IN ('assigned','en_route','in_progress');
```

Constraints protect local row invariants. Application Services enforce multi-row business consistency.

## 9. Transactions

Every business mutation and its event record are committed atomically.

Movement transition persistence must validate expected position and reservation state before updating the logical position and sequence.

## 10. Migrations and backup

Use ordered, versioned migrations. Migrations run as a deployment/startup operation before serving, not per request.

Stage 1 readiness verifies only that an existing database is readable and that its migration-tracking metadata is structurally consistent. It does not create the database, run migrations, or change schema or data. SQLite may create or update transient `-wal`/`-shm` coordination files while a WAL database is read; the database directory must be writable by the readiness process.

Backups must use a SQLite-safe backup method and include restore verification. Protect database files and backups as sensitive operational data.
