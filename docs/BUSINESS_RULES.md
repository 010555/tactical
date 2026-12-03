# BUSINESS_RULES.md

**Status: Approved**

## 1. Request states

Allowed states:

`new`, `assigned`, `en_route`, `in_progress`, `done`, `cancelled`

There is no separate `accepted` state. Acceptance is represented by transition to `en_route` and the `accepted_at` timestamp.

## 2. State transitions

| Current state | Action | Next state |
|---|---|---|
| new | Assign unit | assigned |
| assigned | Unit rejects | new |
| assigned | Dispatcher/Admin cancels assignment before acceptance | new |
| assigned | Unit accepts | en_route |
| en_route | Unit starts work | in_progress |
| in_progress | Unit completes | done |
| Any non-terminal state | Authorized cancellation | cancelled |

`done` and `cancelled` are terminal. They cannot be reopened.

## 3. Acceptance

Acceptance is one atomic business operation:

- request becomes `en_route`;
- `accepted_at` is set;
- unit becomes operationally `en_route`;
- one `unit_accepted` business event is recorded.

There is no separate `unit_started_route` event.

## 4. Assignment and reassignment

Only Admin and Dispatcher may assign or reassign.

A unit may have at most one active request. Reassignment is atomic:

- stop the old unit's movement;
- invalidate its path and release its target reservation safely;
- retain its last completed logical position;
- make the old unit available;
- move the request to `assigned`;
- assign the new unit;
- set `accepted_at` to NULL;
- record reassignment in `order_events`.

The new unit begins movement only after accepting the assignment.

## 5. Help request

After acceptance, a Unit cannot cancel the task or release itself.

It may submit `unit_help_requested` with a reason. The Unit and request remain linked until Dispatcher/Admin decides to keep the assignment, reassign, or cancel it.

## 6. Customer cancellation

There is no Customer account or customer API.

- Before Unit acceptance: Dispatcher may cancel on the customer's behalf.
- After acceptance: Dispatcher records a cancellation request on the customer's behalf.
- Dispatcher or Admin approves or rejects the request.
- Approval cancels the request, releases the unit, stops movement, and releases the reservation atomically.
- Rejection preserves the previous operational state.
- `done` cannot be cancelled; `cancelled` is terminal.

Record source, reason, time, decision, and decision-maker.

## 7. Arrival and destination

Arrival means the Unit's logical position equals the exact destination cell. Visual proximity is not arrival.

Arrival does not start work. The request remains `en_route` until the Unit explicitly starts work.

`unit_arrived` is recorded once per actual arrival. Changing the destination invalidates the previous arrival condition; reaching the new destination may produce a new arrival event.

Destination coordinates must be integer values in `[0, 63]` and refer to walkable cells. A destination cannot be occupied or reserved by another unit.

Multiple requests may share a destination, but units cannot occupy or reserve the same cell simultaneously.

If origin and destination are the same cell, no movement or extra reservation is needed; arrival is recorded once and the request remains `en_route`.

## 8. Destination changes

Destination changes are allowed before `in_progress`, but not for `done` or `cancelled`.

If moving, cancel the old path/transition, release its old target reservation, return to the last completed logical cell, and validate and commit the new destination and event atomically. Recalculate only when the unit is eligible and Simulator is running.

If Offline or Simulator is stopped, save the validated destination and defer path calculation.

On failure, retain the old destination and reservations.

## 9. Unit connection and session loss

Unit application heartbeat: every 5 seconds. After 15 seconds without a valid heartbeat, the unit becomes Offline.

- Valid heartbeat marks the unit Online.
- Heartbeats do not create `order_events` for every ping.
- Online/offline transitions may be broadcast through SSE.
- Offline does not release the request or change `work_status`.

If a Unit session expires during movement, stop movement, invalidate its path, release its target reservation safely, retain the last completed logical position, mark Offline, and retain the assignment.

If it expires during `in_progress`, it remains Busy and assigned, becomes Offline, and does not automatically cancel work.

After re-login, reconcile current account, assignment, request, and simulator state before resuming.

## 10. Atomicity and history

Every business state change and its corresponding `order_events` record must commit in one SQLite transaction. Events are immutable; corrections are represented by a new event, not by editing history.
