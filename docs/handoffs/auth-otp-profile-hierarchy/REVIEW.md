# Code, Security & Performance Review — Signup Email OTP, Password Login, Persistent JWT, Profile Onboarding & Hierarchical Approval

> **Feature Slug:** `auth-otp-profile-hierarchy`
> **Date:** 2026-12-11
> **Verdict:** **Approved** *(Updated auth flow & persistent session re-verification complete)*
> **Scope Audited:** Updated auth and persistence files (`backend/app/modules/auth/{schemas,service,router}.py`, `backend/tests/test_auth_profiles_hierarchy.py`, `frontend/src/lib/{types,api}.ts`, `frontend/src/stores/authStore.ts`, `frontend/src/app/{_layout,index}.tsx`, `frontend/src/app/(auth)/{login,verify-otp}.tsx`, `frontend/src/app/(protected)/_layout.tsx`, `frontend/__tests__/auth_profile_flow.test.tsx`, and `docs/handoffs/auth-otp-profile-hierarchy/TEST_REPORT.md`) alongside all previously verified profile/organization/approval modules.

---

## 1. Executive Summary

The updated auth flow cleanly narrows the 2-minute Email OTP requirement to **Signup** (`POST /api/v1/auth/signup` -> `/verify-otp`), converts **Login** (`POST /api/v1/auth/login`) to direct PostgreSQL Argon2id verification returning an authenticated session immediately (no OTP), and adds shared single-flight startup hydration (`hydrateSessionOnce()`) across `RootLayout` and `ProtectedLayout`.

All security, concurrency, RBAC, privacy, and cache-isolation guarantees from Step 7 (`H-1`–`H-3`, `M-1`–`M-6`, `L-1`–`L-4`) remain intact, with one minor non-blocking `Low` edge case noted below.

---

## 2. Verification of Updated Auth & Persistence Requirements

1. **Signup-Only 2-Minute Email OTP (`backend/app/modules/auth/{schemas,service,router}.py`, `frontend/src/app/(auth)/verify-otp.tsx`):** **Pass**
   - `OtpChallengeResponse.purpose` and `PendingOtpChallenge.purpose` are narrowed to `Literal["signup_email_otp"]`.
   - `signup_user`, `resend_otp_challenge`, and `verify_otp_and_create_session` preserve Argon2id hashing, 120s OTP window, challenge/purpose-bound HMAC digests (`_bound_otp_digest`), `.with_for_update()` row locking, 5-attempt `429` lockout, 30s resend cooldown, and `503` rollback on SMTP failure.
   - `VerifyOtpScreen` updates labels to Signup Verification and retains the `verifiedRedirecting` guard against empty-state flash.

2. **Direct Email + Argon2id Password Login (`backend/app/modules/auth/service.py`, `auth/router.py`, `frontend/src/app/(auth)/login.tsx`):** **Pass**
   - `login_user` enforces IP + email rate limits, runs `verify_dummy_password()` for unknown users (`401`), logs `auth.login_failed` on mismatch (`401`), and checks `user.status != "active"` (`403`) and `not user.is_email_verified` (`403`) **only after** password verification succeeds.
   - `POST /api/v1/auth/login` returns `AuthSessionResponse` directly and sets `HttpOnly; Secure; SameSite=Lax` refresh cookies when `client_type == "web"` (or returns `refresh_token` in JSON for `client_type == "mobile"`).
   - Shared `_create_authenticated_session()` avoids duplicating JWT/session/audit logic between `login_user` and `verify_otp_and_create_session`.
   - `LoginScreen` calls `authApi.login`, persists the session via `applyAuthSession()`, and routes directly to `/profile`.

3. **Persistent Frontend Hydration (`frontend/src/lib/api.ts`, `src/app/_layout.tsx`, `src/app/(protected)/_layout.tsx`, `src/app/index.tsx`):** **Pass**
   - `hydrateSessionOnce()` deduplicates concurrent startup calls from `RootLayout` (`SessionBootstrap`) and `ProtectedLayout`, ensuring only a single refresh rotation request executes across simultaneous mounts.
   - Access tokens remain memory-only in `useAuthStore`; refresh tokens reside in `HttpOnly; Secure; SameSite=Lax` cookies (Web) or `expo-secure-store` (Native)—never `AsyncStorage` or `localStorage`.
   - `OverviewScreen` updates actions dynamically (`My Profile` / `Open Workspace` when authenticated, else `Sign In` / `Create Account`).
   - `queryClient.clear()` in `applyAuthSession()`, `clearSession()`, and cross-user `setSession()` plus user-scoped query keys remain intact.

---

## 3. Non-Blocking Observation (`Low`)

- **L-5 — Generation guard on error cleanup in `restoreSessionFromRefresh()` (`frontend/src/lib/api.ts`):** If `/refresh` succeeds on startup and `/auth/me` fails while a user simultaneously completes a new login in the same narrow window, guarding `clearSession()` with `if (useAuthStore.getState().sessionGeneration === generation)` avoids clearing the newer session.

---

## 4. Test & Verification Summary

- Directly verified updated backend tests (`backend/tests/test_auth_profiles_hierarchy.py`: 7 test functions covering signup OTP expiry/lockout/resend, unverified `403` login block, non-enumerating `401` login, password login issuing JWT without dispatching OTP emails, refresh rotation/reuse revocation, and full hierarchy/profile flows) and frontend tests (`frontend/__tests__/auth_profile_flow.test.tsx`: 7 tests covering signup OTP flow, countdown expiry, direct password login -> `/profile`, `hydrateSessionOnce()` reload persistence, Rollball fields, cross-user `queryClient` clear + submission feedback, and approvals approve/reject).
- Per `docs/handoffs/auth-otp-profile-hierarchy/TEST_REPORT.md`, after the final edits all checks pass: `pytest -v` (`16 passed`), `ruff check .`, `export_openapi.py` (22 routes), `alembic upgrade head; downgrade base`, `npm test` (`11 passed`), `tsc --noEmit`, `eslint .`, and `npx expo export --platform web` (953 modules).
- Live PostgreSQL 16, Redis 7, and live external SMTP remain for staging/Docker Compose smoke verification outside the sandbox.

---

## 5. Final Verdict

**Verdict: `Approved`**
