---
name: architecture-analysis
description: >-
  Inspects the codebase, module boundaries, data flows, and external service
  integrations to identify dependencies, constraints, and risks before planning
  or documenting changes. Don't use for writing unit tests or applying feature
  code edits.
---

# Architecture Analysis

## When to Use
- Before planning a new feature or scaffolding modules.
- When assessing cross-module impact across `frontend/`, `backend/`, persistence, or external integrations.
- When updating `docs/ARCHITECTURE.md` after verified structural changes.

## Execution Procedure
1. **Verify actual repository state**: List directories and read configuration/entry files in `frontend/`, `backend/`, and `docs/ARCHITECTURE.md`. Never assume a framework or module exists until observed.
2. **Map boundaries & data flow**:
   - Trace request paths: UI -> API boundary -> validation/auth -> domain logic -> storage / external provider.
   - Note how user identity and per-record ownership are enforced.
3. **Evaluate against architecture guardrails**:
   - Check that third-party secrets/keys stay server-side in `backend/`.
   - Check that domain rules are decoupled from UI/framework glue.
   - Flag tight coupling, circular dependencies, or missing validation boundaries.
4. **Identify simplest integration path**:
   - Prefer extending existing patterns over introducing new abstractions, queues, or frameworks unless justified by concrete requirements.
5. **Summarize findings**: Report observed structure, dependencies, constraints, and concrete options with tradeoffs.

## Verification
- Confirm every file path, dependency, and boundary named in the analysis was directly observed in the repository.
