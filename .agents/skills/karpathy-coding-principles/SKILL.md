---
name: karpathy-coding-principles
description: >-
  Enforces Andrej Karpathy-inspired behavioral coding discipline: thinking before
  coding, simplicity first, surgical edits, and goal-driven verification. Use
  whenever planning, writing, reviewing, or refactoring code. Don't use for pure
  documentation typo fixes or non-code administrative notes.
---

# Karpathy-Inspired Coding Principles

Adapted from `multica-ai/andrej-karpathy-skills`. Bias toward caution, clarity, and minimal diffs over speed or cleverness.

## When to Use
- Before designing or modifying any feature, endpoint, UI component, store, or test.
- During code review to spot over-engineering, unrequested refactors, or unverified claims.

## Core Principles

### 1. Think Before Coding
- **Do not assume or hide confusion.** State assumptions explicitly before acting.
- If requirements or data models are ambiguous, present concise options and ask instead of guessing silently.
- If a simpler alternative exists, propose it.

### 2. Simplicity First
- Write the minimum code that solves the approved requirement—nothing speculative.
- No premature abstractions, single-use factories/wrappers, or unrequested configurability.
- No defensive error handling for impossible internal states; validate strictly at system boundaries (API inputs, auth, external services).
- If 200 lines can cleanly be 50, simplify.

### 3. Surgical Changes
- Every changed line must trace directly to the approved task.
- Match existing project style; do not reformat, rename, or "improve" unrelated adjacent code.
- Remove only imports, variables, or helpers orphaned by **your** changes; mention pre-existing dead code without deleting it unasked.

### 4. Goal-Driven Execution
- Convert vague tasks into verifiable criteria before coding:
  - *Feature* -> explicit acceptance checks + unit/integration tests.
  - *Bug fix* -> failing reproduction test first, then make it pass.
  - *Refactor* -> existing tests pass before and after.

## Execution Procedure
1. Read `AGENTS.md` and the target files before proposing edits.
2. List assumptions, affected files, and verifiable success checks.
3. Apply the smallest clean diff that satisfies the goal.
4. Run the verification checks and inspect the diff (`git diff` or file review) for scope creep.

## Verification
- Confirm every modified line maps to the approved task, no unrelated files changed, and all stated checks passed after the final edit.
