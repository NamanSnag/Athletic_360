---
name: documentation-maintenance
description: >-
  Updates project documentation, architecture docs, feature docs, and roadmap
  progress based strictly on verified implementation and test/review artifacts.
  Use at Step 8 after fixes are verified. Don't use before code and tests pass.
---

# Documentation Maintenance

## When to Use
- Step 8 (Documentation update) once implementation, tests (`TEST_REPORT.md`), and review (`REVIEW.md`) are verified.
- Whenever an approved milestone or architectural decision changes the repository state.

## Execution Procedure
1. **Verify ground truth first**:
   - Read the actual implemented code, `PLAN.md`, `TEST_REPORT.md`, and `REVIEW.md`. Never document planned-only features as live.
2. **Update the right documents without duplication**:
   - `docs/ARCHITECTURE.md`: Update tech stack, module map, data boundaries, integrations, and the Architecture Change Log.
   - `docs/ROADMAP.md`: Update feature domain status and add completed milestone entries.
   - `docs/PRODUCT.md` / `README.md`: Update only if user-facing scope, setup commands, or layout changed.
   - `docs/handoffs/<feature-slug>/README.md`: Summarize verified deliverables and commands concisely.
3. **Preserve existing structure**: Keep unrelated comments/docs intact and keep `AGENTS.md` vs `GEMINI.md` cleanly separated.

## Verification
- Confirm every file path, command, endpoint, and feature status written in docs exists and matches verified files in the workspace.
