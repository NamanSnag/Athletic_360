# Implementation Plan — Signup Email OTP, Password Login, Persistent JWT, Profile Onboarding & Hierarchical Approval

> **Status:** Approved & Updated (`login` verified via email + password -> persistent JWT; `signup` requires 2-min email OTP)
> **Feature Slug:** `auth-otp-profile-hierarchy`
> **Aligned Baseline:** `AGENTS.md`, `docs/PRODUCT.md`, `docs/ARCHITECTURE.md`, `docs/BUILD_PLAYBOOK.md` (`P1.1-BE`–`P1.3-FE`, `P2.1-BE`, `P3.1-BE` core slice)

---

## 1. Goal

Build a complete, end-to-end **Signup (2-Minute Email OTP), Generic Email + Password Login (Persistent JWT Session), Role Profile Onboarding (Player / Coach / Association), and Hierarchical Approval System** backed by PostgreSQL, Redis, FastAPI, real SMTP email delivery, and unified Expo (Web, iOS, Android).

---

## 2. Confirmed Decisions & Assumptions

1. **Auth Flow (`Signup OTP` + `Password Login` -> Persistent JWT):**
   - **Signup (`POST /api/v1/auth/signup`):** Collects email, password, and display name. Hashes the password with **Argon2id** (`backend/app/core/security.py`) and persists it in PostgreSQL (`is_email_verified=False`). Immediately dispatches a 6-digit OTP via real SMTP valid for **120 seconds (2 minutes)** so the user verifies ownership of the email before signing in.
   - **Signup OTP Verification (`POST /api/v1/auth/verify-otp`):** User enters the 6-digit OTP within the 120-second window. Backend validates the challenge/purpose-bound HMAC-SHA256 OTP digest with row locking (`with_for_update()`), expiry, and attempt limit (`max 5` -> `429`), marks email verified (`is_email_verified=True`), issues a JWT access token + rotating HMAC-SHA256 refresh token (`HttpOnly; Secure; SameSite=Lax` cookie on Web; JSON payload stored in `expo-secure-store` on native mobile), and redirects straight to the Profile page.
   - **Generic Password Login (`POST /api/v1/auth/login`):** Single login endpoint/screen for all roles (`Player`, `Coach`, `Association/Club`, `Super Admin`). User enters email + password (no OTP required on login); backend verifies credentials against PostgreSQL (constant-time dummy check on unknown email; rejects unverified emails `403` and suspended accounts `403`), issues JWT access token + rotating refresh token directly, and redirects to `/profile`.
   - **Frontend Persistence (`useAuthStore` + Root Bootstrap):** Zustand store (`frontend/src/stores/authStore.ts`) holds the JWT `accessToken`, `user`, `roles`, `activeContext`, and profile state in memory across the app. On cold start / page reload (`frontend/src/app/_layout.tsx` + `(protected)/_layout.tsx`), `hydrateSessionOnce()` exchanges the persistent refresh token (`HttpOnly` cookie on Web / `expo-secure-store` on Native) via `/api/v1/auth/refresh` + `/api/v1/auth/me` so the user remains persistently authenticated without storing JWTs in `localStorage`/`AsyncStorage`.
2. **Email Delivery (`A2` — Real External SMTP Only):**
   - Runtime OTP delivery uses configured SMTP credentials from `.env` (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, `SMTP_USE_TLS` / `SMTP_USE_SSL`, `SMTP_TIMEOUT_SECONDS`).
   - No OTP values or raw email addresses are logged (`RedactingJsonFormatter` in `backend/app/core/logging.py`).
   - If SMTP is unconfigured or fails at runtime, the API fails safely (`503 email_delivery_unavailable`) without issuing sessions or leaking credentials/stack traces. Automated tests inject a mock `EmailSender` via FastAPI dependency overrides.
3. **Profile & Hierarchical Approver Rules (`A3`):**
   - **Player (`Rollball`):** Full name, DOB (if age < 18, guardian name + guardian consent required per `AGENTS.md` / `PRD §13.2`), gender, private contact phone, height (cm), weight (kg), dominant side (`lefty` | `righty` | `ambidextrous`), Rollball positions (multi-select from `forward`, `goalie`, `defender`, `snatcher`, plus primary position), jersey number (optional), bio, **State dropdown**, and **Club / District / State Association dropdown** (assigned as primary approver).
   - **Coach:** Full name, DOB, private contact phone, years of experience, certifications/qualifications, bio, **State dropdown**, and **Club / District / State Association dropdown** (assigned as primary approver).
   - **Association / Club Representative:** Organization name, hierarchy level (`club`, `district`, `state`, `national`, `international` backed by configurable `organization_types` per `FR-0002`), State (required for `club`/`district`/`state`), city, registration number, contact email/phone, and **Parent Approver Organization dropdown** routed by hierarchy:
     - `club` / `district` -> `state` approval
     - `state` -> `national` approval
     - `national` -> `international` approval
     - `international` -> `super_admin` approval
   - **Override & Subtree Authority:** Primary approver is the selected organization (or parent org per level); **any verified ancestor organization up the hierarchy chain and `Super Admin` (`super_admin`) can also review, approve, or reject** submissions in their subtree.
4. **Seed Data & Bootstrap Handling (`A4`):**
   - Seed **States list** (28 Indian States + 8 Union Territories) + **Organization Types** + **Role Catalogue** in Alembic migration.
   - Seed **Super Admin** account via an explicit idempotent seed mechanism reading `SEED_SUPER_ADMIN_EMAIL` and `SEED_SUPER_ADMIN_PASSWORD` from `.env` (rejecting insecure/placeholder defaults in staging/production; never hardcoding live credentials in source code).
   - Associations and Clubs are created purely through signup/profile onboarding.
   - **Day-1 Bootstrap Edge Case:** Because no Associations/Clubs are seeded initially, if no verified parent organization exists yet in the expected upper tier (e.g., first `National` org before an `International` org exists, or a `Player`/`Club` before a verified `State` org exists in that State), the onboarding API/UI explicitly shows *"No verified [upper-tier] association registered yet — routes to Super Admin for bootstrap review"* (`approver_org_id = None`, `super_admin` queue). Once higher-tier orgs are verified, dropdowns populate dynamically and enforce hierarchical selection.
5. **Out-of-Scope (Kept Minimal per Karpathy Principles):**
   - Teams/rosters (Phase 4), tournaments/fixtures (Phase 5), live match scoring (Phase 6), S3 file/document uploads (Phase 3 P1 — metadata/text fields only here), and social discovery feeds (Phase 8).

---

## 3. Architecture & Module Layout

### Backend (`backend/`)
- `app/core/config.py` — Add `otp_ttl_seconds` (default `120`, range `60..120`), `otp_resend_cooldown_seconds` (`30`), `otp_max_attempts` (`5`), `smtp_*` settings, `seed_super_admin_*` settings, and production validation guardrails.
- `app/core/email.py` — `EmailSender` protocol + `SmtpEmailSender` implementation (standard `smtplib` with `STARTTLS` / `SSL` and strict timeout) + FastAPI dependency `get_email_sender`.
- `app/modules/auth/` — Models (`User`, `AccountCredential`, `VerificationToken`, `Session`), service (signup, login, 2-min OTP issue/verify/resend, refresh rotation with family reuse revocation, logout, Redis rate limiting), schemas (`StrictBaseSchema` with `extra="forbid"`), and router (`/api/v1/auth/*`).
- `app/modules/authz/` — Models (`Role`, `UserRoleAssignment`), dependencies (`get_current_user`, `require_active_user`, `require_super_admin`, org/hierarchy subtree scope resolver).
- `app/modules/audit/` — Immutable `AuditLog` + `VerificationDecision` models & helper (`record_audit_event`) using keyed HMAC-SHA256 pseudonyms.
- `app/modules/organizations/` — Models (`State`, `OrganizationType`, `Organization`), directory dropdown endpoints (`/api/v1/directory/states`, `/api/v1/directory/organizations`, `/api/v1/directory/organization-types`), org registration service & router.
- `app/modules/profiles/` — Models (`AthleteProfile`, `CoachProfile`), onboarding/submission/resubmit/view endpoints (`/api/v1/profiles/me`, `/api/v1/profiles/player`, `/api/v1/profiles/coach`, `/api/v1/profiles/association`), minor consent validation, and approval workflow endpoints (`/api/v1/approvals/*`).
- `app/scripts/seed_super_admin.py` — Idempotent CLI seed script reading `.env` credentials (`SEED_SUPER_ADMIN_EMAIL` / `SEED_SUPER_ADMIN_PASSWORD`).
- `alembic/versions/0002_auth_profiles_org_hierarchy.py` — Schema migration + seed for `states`, `organization_types`, and `roles`.

### Frontend (`frontend/`)
- `src/lib/api.ts` & `src/lib/types.ts` — Typed API methods matching exported `backend/openapi.json`, including `refreshAccessToken` single-flight wiring (`HttpOnly` cookie on Web, `SecureStore` refresh token on Native).
- `src/stores/authStore.ts` — Add `roles`, `requiresProfileSetup`, `profileType`, and `clearSession` cleanup.
- `src/components/` — Minimal reusable `TextField.tsx`, `SelectField.tsx` (cross-platform dropdown modal), and `OtpCountdown.tsx` (live `02:00` countdown). Update `AppShell.tsx` navigation for Auth / Profile / Approvals visibility.
- `src/app/(auth)/` — `signup.tsx`, `login.tsx` (remove Phase 0 preview shortcut), `verify-otp.tsx` (2-minute timer + 6-digit input + resend).
- `src/app/(protected)/` — `_layout.tsx` (session guard), `profile.tsx` (Player / Coach / Association onboarding form + verification status & approver view), `approvals.tsx` (hierarchical approval queue for Club/District/State/National/International admins & Super Admin), `dashboard.tsx` (status overview + context switcher).

---

## 4. Data Model Summary

- **`users`:** `id` (UUID), `email` (unique, lowercased, indexed), `display_name`, `is_email_verified` (`bool`), `status` (`active` | `suspended`), `last_login_at`, plus `BaseModel` timestamps/soft-delete columns.
- **`account_credentials`:** `user_id` (unique FK -> `users`), `password_hash` (Argon2id), `password_updated_at`.
- **`verification_tokens`:** `user_id` (FK -> `users`), `purpose` (`signup_email_otp` | `login_email_otp`), `challenge_token_hash` (unique HMAC-SHA256), `otp_hash` (HMAC-SHA256), `expires_at` (`now + 120s`), `attempts`, `max_attempts` (`5`), `consumed_at`.
- **`sessions`:** `user_id` (FK -> `users`), `family_id` (UUID), `refresh_token_hash` (unique HMAC-SHA256), `client_type` (`web` | `mobile`), `expires_at`, `revoked_at`, `replaced_by_session_id`.
- **`states`:** `country_code` (`IN`), `code` (unique), `name` (36 Indian States/UTs seeded).
- **`organization_types`:** `code` (`international` | `national` | `state` | `district` | `club`), `name`, `hierarchy_rank` (`1..5`), `approver_type_code` (nullable).
- **`organizations`:** `name`, `org_type_id` (FK), `sport_id` (FK -> `sports`, default Rollball), `state_id` (FK -> `states`, nullable), `parent_org_id` (self-FK, nullable), `registration_number`, `city`, `contact_email`, `contact_phone`, `verification_status` (`pending` | `verified` | `rejected`), `created_by_user_id` (FK -> `users`), `reviewed_by_user_id` (FK nullable), `reviewed_at`, `rejection_reason`.
- **`roles` & `user_role_assignments`:** Seeded roles (`super_admin`, `federation_admin`, `association_admin`, `club_admin`, `player`, `coach`) mapped to users with optional `organization_id` scope (`is_active`).
- **`athlete_profiles`:** `user_id` (unique FK -> `users`), `sport_id` (FK), `full_name`, `date_of_birth`, `gender`, `phone`, `height_cm`, `weight_kg`, `dominant_side` (`lefty` | `righty` | `ambidextrous`), `playing_positions` (JSON array of `forward` | `goalie` | `defender` | `snatcher`), `primary_position`, `jersey_number`, `bio`, `is_minor`, `guardian_name`, `guardian_consent`, `state_id` (FK -> `states`), `approver_org_id` (FK -> `organizations`, nullable for bootstrap), `verification_status` (`pending` | `verified` | `rejected`), `reviewed_by_user_id` (FK nullable), `reviewed_at`, `rejection_reason`.
- **`coach_profiles`:** `user_id` (unique FK -> `users`), `sport_id` (FK), `full_name`, `date_of_birth`, `phone`, `experience_years`, `certifications`, `bio`, `state_id` (FK -> `states`), `approver_org_id` (FK -> `organizations`, nullable for bootstrap), `verification_status` (`pending` | `verified` | `rejected`), `reviewed_by_user_id` (FK nullable), `reviewed_at`, `rejection_reason`.
- **`verification_decisions` & `audit_logs`:** Immutable audit history recording every org/profile approval, rejection, actor, org scope, reason, and timestamp.

---

## 5. API Contract (`backend/app/api/v1/`)

- **Auth (`/api/v1/auth`):**
  - `POST /signup` -> creates user + hashed password, sends 2-min OTP, returns `{ challenge_token, expires_in_seconds, message }`.
  - `POST /verify-otp` -> verifies 6-digit signup OTP within 120s window; sets `HttpOnly` refresh cookie (Web) or returns `refresh_token` (Mobile when `client_type="mobile"`); returns `{ access_token, token_type, expires_in, user, roles, active_context, requires_profile_setup, refresh_token? }`.
  - `POST /resend-otp` -> enforces 30s cooldown & Redis rate limit, invalidates prior OTP, emails fresh 2-min OTP.
  - `POST /login` -> verifies email + Argon2id password from PostgreSQL (requires verified & active user; no OTP), sets `HttpOnly` refresh cookie (Web) or returns `refresh_token` (Mobile), and returns `AuthSessionResponse` directly.
  - `POST /refresh` -> rotates refresh token (detects reuse & revokes whole token family).
  - `POST /logout` -> revokes session family and clears Web refresh cookie.
  - `GET /me` -> returns authenticated user, roles, active context, and `requires_profile_setup`.
  - `POST /context` -> switches active role/organization context after verifying user holds that assignment.
- **Directory (`/api/v1/directory`):**
  - `GET /states` -> list seeded states.
  - `GET /organization-types` -> list configurable org hierarchy levels.
  - `GET /organizations` -> filter verified organizations by `state_id`, `level` (`club`, `district`, `state`, `national`, `international`), or `parent_org_id` for dropdowns.
- **Profiles & Onboarding (`/api/v1/profiles`):**
  - `GET /me` -> returns user's current Player profile, Coach profile, and/or submitted Organizations with verification status & assigned approver details.
  - `PUT /player` -> creates/updates Player profile + assigns approver org (`pending` review); enforces minor consent when age < 18.
  - `PUT /coach` -> creates/updates Coach profile + assigns approver org (`pending` review).
  - `POST /association` -> submits a new Organization (`club` | `district` | `state` | `national` | `international`) with parent org / state routing (`pending` review).
- **Approvals (`/api/v1/approvals`):**
  - `GET /queue` -> returns pending Organizations and pending Player/Coach profiles authorized for the caller's verified org subtree (or all pending for `super_admin`).
  - `POST /organizations/{org_id}/decision` -> `approve` or `reject` (reason required on reject); activates org & assigns creator's scoped org admin role upon approval.
  - `POST /profiles/{profile_type}/{profile_id}/decision` -> `approve` or `reject` Player or Coach profile; activates scoped `player`/`coach` role on approval.

---

## 6. Ordered Implementation Tasks

1. **Task 1 — Config & SMTP Mailer (`backend/app/core/`):** Add OTP/SMTP/Seed settings + production guardrails to `config.py`, `.env.example`, and create `email.py` with `SmtpEmailSender`.
2. **Task 2 — Models & Alembic Migration (`0002`):** Implement `auth`, `authz`, `audit`, `organizations`, and `profiles` SQLAlchemy models; register in `alembic/env.py`; create `0002_auth_profiles_org_hierarchy.py` with States, OrganizationTypes, and Roles seed data + `seed_super_admin.py` script.
3. **Task 3 — Auth + 2-Minute OTP + Session Rotation:** Implement `auth` service/schemas/router with Argon2id, 120s HMAC-SHA256 OTP, Redis rate limiting (with safe in-memory fallback only if configured for unit test overrides; real Redis in app), Web cookie + Mobile JSON refresh transport, and family reuse revocation.
4. **Task 4 — Authz, Directory & Profiles/Hierarchy Services:** Implement `authz` subtree/super-admin guards, `organizations` directory & hierarchy validation (`club/district -> state -> national -> international -> super_admin`), `profiles` endpoints (Player Rollball fields, Coach fields, Association submission), and `approvals` decision endpoints + `audit` logging.
5. **Task 5 — Wire Router & Export OpenAPI:** Mount all v1 routers in `backend/app/api/v1/router.py`, run `backend/scripts/export_openapi.py backend/openapi.json`, and run backend linting/tests (`ruff`, `pytest`).
6. **Task 6 — Frontend Auth, OTP & API Wiring (`frontend/`):** Update `api.ts`, `authStore.ts`, `TextField`, `SelectField`, `OtpCountdown`; build `(auth)/signup.tsx`, `(auth)/login.tsx`, `(auth)/verify-otp.tsx`, and `(protected)/_layout.tsx`.
7. **Task 7 — Frontend Profile Onboarding & Approvals Queue (`frontend/`):** Build `(protected)/profile.tsx` (Player Rollball form, Coach form, Association hierarchy form, status badges) and `(protected)/approvals.tsx` (review queue for org admins & Super Admin), plus `AppShell.tsx` nav integration.
8. **Task 8 — Independent Testing (`tester`) & Security/Code Review (`reviewer`):** Write and execute comprehensive unit + integration tests (`backend/tests/`, `frontend/__tests__/`), run `tsc --noEmit`, `expo lint`, `npx expo export --platform web`, `pytest`, `ruff`, and produce `TEST_REPORT.md` and `REVIEW.md`.
9. **Task 9 — Documentation (`documenter`):** Update `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, and handoff `README.md` after verification passes.

---

## 7. Security, Privacy & Reliability Checks

- **No account enumeration:** Generic messages on login failure (`Invalid credentials`) and constant-time Argon2id check even on unknown email.
- **OTP window & brute-force defense:** Strictly enforced `120s` expiry (`VerificationToken.expires_at`), HMAC-SHA256 hashing of OTPs in PostgreSQL, single-use `consumed_at`, max `5` verification attempts, and Redis rate limiting on `/signup`, `/login`, `/verify-otp`, `/resend-otp`.
- **Token storage boundary:** Access tokens kept in memory only (`useAuthStore`); refresh tokens stored in `HttpOnly; Secure; SameSite=Lax` cookies on Expo Web and `expo-secure-store` on iOS/Android; zero tokens in `AsyncStorage` or `localStorage`.
- **Minor safeguarding (`PRD §13.2`):** Player profiles under 18 require `guardian_name` and `guardian_consent=True`; sensitive fields (`phone`, `email`, `date_of_birth`, `guardian_name`) remain hidden from unauthorized callers.
- **Cross-org / RBAC isolation:** Every approval queue query and decision endpoint verifies caller owns an active `super_admin` assignment OR an active verified admin assignment on the target's `approver_org_id` or a verified ancestor organization (`403` otherwise).
- **Strict validation:** All request/response schemas inherit `StrictBaseSchema` (`extra="forbid"`).

---

## 8. Acceptance & Verification Criteria

- **Backend:**
  - `uv run alembic upgrade head` cleanly migrates PostgreSQL (and SQLite unit fixtures pass).
  - `uv run pytest` passes all tests covering: Argon2id password hashing, generic login + 2-min OTP issuance, expired OTP (`>120s`) rejection, wrong OTP attempt lockout (`>=5`), refresh token rotation & reuse family revocation, Web cookie vs Mobile JSON refresh, minor player consent validation, Player Rollball attributes (`height`, `weight`, `lefty`/`righty`, `forward`/`goalie`/`defender`/`snatcher`), hierarchical approval routing (`club/district -> state -> national -> international -> super_admin`), ancestor override, cross-org `403` isolation, and SMTP failure fallback.
  - `uv run ruff check .` passes with 0 errors.
- **Frontend:**
  - `npx tsc --noEmit`, `npx expo lint`, `npm test`, and `npx expo export --platform web` all pass with 0 errors.
  - Component/flow tests verify signup -> 2-min OTP verification -> redirect to `/profile`, conditional Player/Coach/Association form fields, dropdown filtering by State/level, and Approvals queue actions.
