---
name: code-review
description: >-
  Performs structured, read-only code reviews of diffs and files for correctness,
  simplicity, maintainability, and test coverage, reporting severity-ranked
  findings. Don't use for modifying application code or running deep
  security/performance audits alone (pair with security-performance-review).
---

# Code Review

## When to Use
- Step 6 (Code review) after implementation and automated tests are complete.
- Step 7 re-review after the Developer Agent fixes prior findings.

## Execution Procedure
1. **Inspect context & diff**: Read `AGENTS.md`, the approved `PLAN.md`, `TEST_REPORT.md`, and every changed/created file in full context.
2. **Audit correctness & scope**:
   - Verify implementation matches approved requirements without unrequested features or unrelated edits.
   - Check logic bugs, off-by-one errors, async/state races, timezone/date handling, and error recovery paths.
3. **Audit simplicity & Karpathy compliance**:
   - Flag over-engineered abstractions, duplicated logic, dead code introduced by the change, or needlessly broad refactors.
4. **Audit test coverage**:
   - Independently confirm tests exist for happy paths, invalid inputs, and edge cases—never assume coverage from a summary alone.
5. **Classify & report findings**:
   - Group findings by severity: **Critical**, **High**, **Medium**, **Low**.
   - Include `file:line`, what is wrong, why it matters, and a concrete minimal fix.
   - Save to `docs/handoffs/<feature-slug>/REVIEW.md` with verdict: `Approved`, `Changes Requested`, or `Blocked`.

## Verification
- Confirm no application files were modified during review and every finding cites an observed file path and line range.
