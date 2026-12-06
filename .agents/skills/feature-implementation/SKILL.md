---
name: feature-implementation
description: >-
  Executes an approved implementation plan surgically while preserving existing
  architecture, privacy/security boundaries, and clean code discipline. Use only
  after human approval of a plan. Don't use for unapproved feature work or
  read-only code reviews (use feature-planning or code-review instead).
---

# Feature Implementation

## When to Use
- Step 4 (Implementation) after a plan in `docs/handoffs/<feature-slug>/PLAN.md` (or inline plan) has explicit human approval.
- Step 7 (Fixes) when resolving verified findings from `TEST_REPORT.md` or `REVIEW.md`.

## Execution Procedure
1. **Confirm approval & context**: Read the approved `PLAN.md`, `AGENTS.md`, `docs/ARCHITECTURE.md`, and all target files before editing.
2. **Implement task by task**:
   - Follow the plan order and `karpathy-coding-principles` (minimal code, surgical edits, match existing style).
   - Enforce authentication, user-ownership checks, and schema validation on all new/modified endpoints and inputs.
   - Keep secrets/API keys server-side and handle external service failures safely.
3. **Stay strictly in scope**: If you discover a missing requirement or architectural conflict, stop and surface it rather than inventing workarounds or refactoring unrelated code.
4. **Run local verification**:
   - Execute relevant unit tests, type checks, linters, or build checks after the final edit.
5. **Prepare handoff**: Summarize changed files, commands run with exact outputs, and any notes for `tester` and `reviewer`.

## Verification
- Confirm all approved plan tasks are implemented, no unapproved files or features were added, and all executed checks passed after your final edit.
