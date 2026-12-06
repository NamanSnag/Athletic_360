---
name: security-performance-review
description: >-
  Audits changes for security, personal data privacy, input validation, and
  performance bottlenecks. Use alongside code-review for backend endpoints,
  auth, stores, and API integrations. Don't use for pure CSS/copy edits with
  no data or logic changes.
---

# Security, Privacy & Performance Review

## When to Use
- Reviewing authentication, user profiles, CRUD endpoints, global stores, or third-party/AI integrations.

## Execution Procedure
1. **Authentication & Authorization**:
   - Verify every endpoint/query scopes data to the authenticated user (`current_user.id` ownership check, no IDOR).
   - Verify password/token handling (access token in memory, refresh token in `SecureStore`), session expiration, and rate limiting on auth routes.
2. **Privacy & Validation**:
   - Check strict server-side schema validation (`ConfigDict(extra="forbid")`) and sanitization on all inputs.
   - Ensure sensitive user fields, credentials, tokens, and raw prompts/secrets are excluded from structured logs and sanitized client error responses.
3. **Performance & Resource Discipline**:
   - Check for N+1 database queries, unbounded queries missing pagination/limits, oversized payloads, missing timeouts on HTTP/external calls, async store race conditions, and unnecessary UI re-renders.
4. **Report findings**: Assign `Critical` / `High` / `Medium` / `Low` severity with concrete remediation steps in `REVIEW.md`.

## Verification
- Confirm every security, privacy, and performance check was traced directly against the inspected code paths and dependencies.
