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
- API endpoint change: docs/API.md, docs/AUTHENTICATION.md or docs/RBAC.md as relevant, docs/TESTING.md.
- schema change: docs/DATABASE.md, docs/API.md, docs/BUSINESS_RULES.md, docs/TESTING.md.
- event change: docs/BUSINESS_RULES.md, docs/DATABASE.md, docs/SSE.md, docs/TESTING.md.
- movement change: docs/SIMULATOR.md, docs/PATHFINDING.md, docs/FRONTEND.md, docs/TESTING.md.

## 5. Implementation quality

Prefer first-principles reasoning, small testable changes, explicit invariants, and failure-mode analysis. Avoid adding dependencies or infrastructure without a demonstrated need.

## 6. Reuse and licensing

The Tactical project is proprietary and is governed by the `LICENSE` file in the repository.

Public availability of the repository does not grant permission to copy, reuse, modify, distribute, sublicense, or commercially or operationally exploit the project's code, documentation, or other protected materials without prior written permission from the rights holder.

Any permitted exception must be explicitly authorized in writing by the rights holder.

Before incorporating third-party source code or assets, review their applicable license terms, including attribution, modification, distribution, and commercial-use conditions. The project's proprietary license does not replace or override third-party licenses.

## 7. Review checklist

- Does the change preserve approved scope?
- Are role and resource boundaries enforced server-side?
- Are business changes atomic with event history?
- Is SQLite still the source of truth?
- Are SSE events published after Commit?
- Are failure and recovery paths explicit?
- Are tests included?
- Are docs updated?
