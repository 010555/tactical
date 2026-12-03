# CONTRIBUTING.md

## 1. Purpose

This document defines how Tactical documentation and future implementation changes should be proposed and reviewed.

## 2. Approval boundaries

- A document draft is not approved until the user explicitly approves the presented content.
- Approval of documentation is not authorization to implement it.
- No code, project-file, database, deployment, staging, commit, or push operation should occur without explicit authorization for that action.
- Do not silently change approved business or architecture decisions.

## 3. Change proposals

A proposal should identify:
- affected document(s) or module(s);
- current behavior;
- proposed behavior;
- reason and trade-offs;
- compatibility impact;
- tests required;
- security and operational implications.

## 4. Cross-document consistency

When a contract changes, update all dependent documents in the same review cycle. Examples:
- API endpoint change: API.md, AUTHENTICATION.md or RBAC.md as relevant, TESTING.md.
- schema change: DATABASE.md, API.md, BUSINESS_RULES.md, TESTING.md.
- event change: BUSINESS_RULES.md, DATABASE.md, SSE.md, TESTING.md.
- movement change: SIMULATOR.md, PATHFINDING.md, FRONTEND.md, TESTING.md.

## 5. Implementation quality

Prefer first-principles reasoning, small testable changes, explicit invariants, and failure-mode analysis. Avoid adding dependencies or infrastructure without a demonstrated need.

## 6. Reuse and licensing

Do not copy third-party source or assets without reviewing license, attribution, modification, distribution, and commercial-use conditions. The project license remains undecided; do not invent or add a LICENSE file until the owner selects a policy.

## 7. Review checklist

- Does the change preserve approved scope?
- Are role and resource boundaries enforced server-side?
- Are business changes atomic with event history?
- Is SQLite still the source of truth?
- Are SSE events published after Commit?
- Are failure and recovery paths explicit?
- Are tests included?
- Are docs updated?
