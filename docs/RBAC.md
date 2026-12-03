# RBAC.md

**Status: Approved**

## 1. Roles

Exactly three roles exist in the MVP: `admin`, `dispatcher`, and `unit`.

## 2. General rules

- Authenticate before authorization.
- Check role and resource scope on every operation.
- Apply authorization to reads, writes, SSE Snapshot, and Replay.
- Never trust a user ID, role, or unit identity supplied by the client.
- Return 404 when resource existence is intentionally hidden from an out-of-scope user.
- Authentication and authorization are separate controls.

## 3. Admin

Admin may manage users and roles, inspect operational resources, perform administrative request operations, and start/stop/query Simulator operations.

Admin-only actions include user administration and Simulator control.

## 4. Dispatcher

Dispatcher manages requests and operational assignments within the platform's permitted scope:

- create and inspect requests;
- update permitted request fields;
- assign and reassign units;
- manage cancellation requests;
- inspect operational units;
- make operational decisions after help requests.

Dispatcher cannot manage user roles or perform Admin-only system controls.

## 5. Unit

A Unit account is linked to exactly one unit.

A Unit may:
- view its own unit;
- view only its currently assigned request;
- update its own location;
- accept or reject its current assignment;
- start and complete its current work;
- request help.

A Unit cannot:
- access another unit;
- access a request not currently assigned to it;
- change request ownership or assignment;
- change protected request fields;
- cancel a task after acceptance;
- infer access from historical assignment.

When no current request exists, the Unit receives an empty request collection. After reassignment succeeds, the old Unit loses access to the request; a request lookup outside its scope returns 404.

## 6. Manager/member model

No project-manager or membership model exists in Tactical MVP. Do not import authorization rules from unrelated projects.

## 7. Enforcement

Authorization must be performed server-side in Application Services or the appropriate authorization boundary, not only in UI controls. Every subresource and aggregate must respect the same resource scope.
