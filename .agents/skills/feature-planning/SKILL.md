---
name: feature-planning
description: >-
  Turns a feature request into a structured, testable implementation plan with
  task breakdown, dependencies, risks, and human approval gates. Use during
  requirement analysis and planning before writing application code. Don't use
  for implementing already-approved plans (use feature-implementation).
---

# Feature Planning

## When to Use
- Starting a new project, domain module, API integration, or major change.
- Whenever requirements need decomposition and human sign-off before coding.

## Execution Procedure
1. **Gather context**: Read `AGENTS.md`, `docs/PRODUCT.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, and inspect existing `frontend/` and `backend/` files (if initialized).
2. **Clarify ambiguities**: Surface unclear requirements, UX choices, data retention rules, or scope boundaries. Ask the user before locking assumptions.
3. **Assess security & privacy boundaries**:
   - Identify PII/sensitive fields and required auth/ownership/validation checks.
   - If external APIs or AI services are involved, specify server-side key isolation, timeouts, and failure fallback handling.
4. **Decompose into small tasks**:
   - Break work into ordered, minimal, independently verifiable steps.
   - Explicitly list files expected to be created or modified, dependencies, and out-of-scope items.
5. **Define test & verification criteria**:
   - Specify unit tests, integration tests, and edge cases required for `tester` and `reviewer`.
6. **Write the plan artifact**:
   - Save to `docs/handoffs/<feature-slug>/PLAN.md` (create the folder if needed).
   - Stop and request **human approval (Step 3)** before any implementation begins.

## Verification
- Confirm `PLAN.md` covers goal, assumptions, file list, ordered tasks, risks/safety checks, and acceptance criteria, and contains zero speculative code implementations.
