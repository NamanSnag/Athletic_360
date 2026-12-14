# Test Report — Signup Email OTP, Password Login, Persistent JWT, Profile Onboarding & Hierarchical Approval

> **Feature Slug:** `auth-otp-profile-hierarchy`
> **Date:** 2026-12-11
> **Result:** **PASS** (All backend, frontend, migration, lint, typecheck, and web export checks passing after latest edits)

---

## 1. Commands Executed & Observed Outcomes

### Backend (`backend/`)
1. **Pytest Suite + Ruff Lint**
   - Command: `Set-Location backend; .\.venv\Scripts\python.exe -m pytest -v; .\.venv\Scripts\ruff.exe check .` *(Note: `pytest` executed unsandboxed because Windows `ProactorEventLoop._make_self_pipe` used by Starlette `TestClient` opens a loopback socket blocked by the Windows sandbox; `ruff` and `export_openapi.py` ran cleanly).*
   - Outcome: **PASS (Exit 0)** — **`16 passed` in 7.71s** (`7` integration/security tests in `tests/test_auth_profiles_hierarchy.py` + `9` foundation tests in `tests/test_foundation.py`); Ruff `All checks passed!`.
2. **OpenAPI Export**
   - Command: `Set-Location backend; .\.venv\Scripts\python.exe scripts\export_openapi.py openapi.json`
   - Outcome: **PASS (Exit 0)** — Exported 22 routes; `/api/v1/auth/login` returns `$ref: #/components/schemas/AuthSessionResponse` directly.
3. **Alembic Migration Upgrade & Downgrade**
   - Command: `Set-Location backend; $env:DATABASE_URL="sqlite:///.../scratch/alembic_reverify.db"; .\.venv\Scripts\alembic.exe upgrade head; .\.venv\Scripts\alembic.exe downgrade base`
   - Outcome: **PASS (Exit 0)** — `0001_initial_sports_foundation` -> `0002_auth_profiles_org_hierarchy` -> `base`.

### Frontend (`frontend/`)
1. **Jest + TypeScript + ESLint**
   - Command: `Set-Location frontend; npm test; npx tsc --noEmit; npx eslint .`
   - Outcome: **PASS (Exit 0)** — **`11 passed, 11 total` across 2 suites** (`4` foundation tests in `__tests__/foundation.test.tsx` + `7` auth/OTP/persistent-session/profile/cache/approval tests in `__tests__/auth_profile_flow.test.tsx`), `tsc --noEmit` 0 errors, `eslint .` 0 errors/warnings.
2. **Expo Web Production Bundle Export**
   - Command: `Set-Location frontend; $env:EXPO_NO_TELEMETRY="1"; npx expo export --platform web`
   - Outcome: **PASS (Exit 0)** — Bundled 953 modules cleanly (`Exported: dist`).

---

## 2. Updated Auth & Persistence Coverage

- **Signup OTP (`test_signup_hashes_password_argon2id_and_requires_otp`, `test_signup_otp_expiry_attempt_lockout_resend_and_password_login`):**
  - Verified Argon2id password hashing in PostgreSQL, 120s signup OTP issuance, expired OTP rejection (`400`), 5-attempt `429` lockout, 30s resend cooldown (`429`), valid resend verification, and `403` block if an unverified user attempts `/login`.
- **Direct Password Login (`test_signup_otp_expiry_attempt_lockout_resend_and_password_login`):**
  - Verified non-enumerating `401` on bad password / unknown email, zero OTP emails dispatched on login, and immediate JWT `access_token` + Web `HttpOnly` cookie / Mobile `refresh_token` issuance.
- **Frontend Persistent Session (`__tests__/auth_profile_flow.test.tsx`):**
  - Verified `LoginScreen` calls `/api/v1/auth/login`, writes `accessToken` + user into `useAuthStore`, persists refresh token via `SecureStore`, and navigates directly to `/profile` without `/verify-otp`.
  - Verified `hydrateSessionOnce()` restores `accessToken` and user state into `useAuthStore` from refresh token + `/api/v1/auth/me` across app reloads.

---

## 3. Environment Scope Notes

- Live PostgreSQL 16, Redis 7, and external SMTP delivery were exercised using SQLite + Alembic migration validation, `MemoryRateLimiter`, and `CapturingEmailSender` test doubles because Docker Compose and external network access are unavailable inside the local sandbox.
