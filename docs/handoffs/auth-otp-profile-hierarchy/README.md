# Auth, 2-Minute Email OTP, Profile Onboarding & Hierarchical Approval

> **Status:** Verified & Approved (`REVIEW.md`: Approved, `TEST_REPORT.md`: PASS)
> **Artifacts:** [PLAN.md](PLAN.md) · [TEST_REPORT.md](TEST_REPORT.md) · [REVIEW.md](REVIEW.md)

---

## Delivered Capabilities

### 1. Backend (`backend/`)
- **Core Infrastructure:**
  - `app/core/config.py` & `.env.example`: Added `OTP_TTL_SECONDS` (`120`, bounded `60..120`), `OTP_RESEND_COOLDOWN_SECONDS`, `OTP_MAX_ATTEMPTS`, `COOKIE_SECURE`, external `SMTP_*` settings with staging/production guardrails, and `SEED_SUPER_ADMIN_*` settings.
  - `app/core/email.py`: `EmailSender` protocol and real `SmtpEmailSender` (`STARTTLS`/`SSL`, timeout, sanitized `EmailDeliveryError` -> `503`).
  - `app/core/rate_limit.py`: Redis fixed-window `RedisRateLimiter` across `/signup`, `/login`, `/resend-otp`, `/verify-otp`, `/refresh`, and `/logout`.
  - `app/core/seed_data.py` & `alembic/versions/0002_auth_profiles_org_hierarchy.py`: Schema migration + seeded 36 Indian States/UTs, 5 `OrganizationType` levels (`international`, `national`, `state`, `district`, `club`), and 6 RBAC `Role` records (`super_admin`, `federation_admin`, `association_admin`, `club_admin`, `player`, `coach`).
  - `app/scripts/seed_super_admin.py`: Idempotent CLI script (`uv run python -m app.scripts.seed_super_admin`) seeding Super Admin from `.env`.
- **Auth & Sessions (`app/modules/auth/`, `app/modules/authz/`, `app/modules/audit/`):**
  - `POST /api/v1/auth/signup` (Argon2id password hashing + 6-digit challenge/purpose-bound HMAC-SHA256 email OTP valid for 120 seconds) & `POST /api/v1/auth/verify-otp` / `POST /api/v1/auth/resend-otp`.
  - `POST /api/v1/auth/login` (email + Argon2id password check against PostgreSQL, verified email required, no OTP required -> issues JWT access token + rotating refresh session directly).
  - `POST /api/v1/auth/refresh`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`, `POST /api/v1/auth/context`.
  - Row-locked (`with_for_update()`) OTP verification and rotating refresh token sessions (`HttpOnly; Secure; SameSite=Lax` cookie on Web; JSON token stored in `expo-secure-store` on native mobile) with cross-channel downgrade protection and family reuse revocation.
- **Directory, Profiles & Hierarchical Approvals (`app/modules/organizations/`, `app/modules/profiles/`):**
  - `GET /api/v1/directory/states`, `GET /api/v1/directory/organization-types`, `GET /api/v1/directory/organizations` (verified orgs filtered by `state_id`, `level`, `parent_org_id`).
  - `GET /api/v1/profiles/me`, `PUT /api/v1/profiles/player` (Rollball `height_cm`, `weight_kg`, `dominant_side`: `lefty`/`righty`/`ambidextrous`, `playing_positions`: `forward`/`goalie`/`defender`/`snatcher`, `primary_position`, under-18 `guardian_name` + `guardian_consent`, State & Club/Association approver), `PUT /api/v1/profiles/coach`, `POST /api/v1/profiles/association`, `PUT /api/v1/profiles/association/{org_id}`.
  - `GET /api/v1/approvals/queue`, `POST /api/v1/approvals/organizations/{org_id}/decision`, `POST /api/v1/approvals/profiles/{profile_type}/{profile_id}/decision` enforcing `club/district -> state -> national -> international -> super_admin` hierarchy, ancestor override, Day-1 Super Admin bootstrap, cross-org `403` isolation, and immutable `VerificationDecision` + `AuditLog` entries.

### 2. Frontend (`frontend/`)
- **Auth & OTP Flows:** `src/app/(auth)/signup.tsx`, `verify-otp.tsx` (2-minute signup OTP verification), `login.tsx` (direct email + password JWT login), root persistent session hydration via `hydrateSessionOnce()` in `src/app/_layout.tsx` & `(protected)/_layout.tsx`, plus single-flight refresh and `queryClient` cross-user isolation in `src/lib/api.ts` & `src/stores/authStore.ts`.
- **Onboarding & Approvals:** `src/app/(protected)/profile.tsx` (Player / Coach / Association role selector, State & verified Club/Association dropdowns via `SelectField`, status cards, edit/resubmit), `src/app/(protected)/approvals.tsx` (Pending/Verified/Rejected review queue with Approve & Reject-with-reason), and `src/app/(protected)/dashboard.tsx` (role context switcher).

---

## Verified Local Commands

- Backend:
  - `Set-Location backend; .\.venv\Scripts\python.exe -m pytest -v` -> `16 passed`
  - `Set-Location backend; .\.venv\Scripts\ruff.exe check .` -> `All checks passed!`
  - `Set-Location backend; .\.venv\Scripts\python.exe scripts\export_openapi.py openapi.json` -> Exit `0`
- Frontend:
  - `Set-Location frontend; npm test` -> `11 passed` (2 suites)
  - `Set-Location frontend; npx tsc --noEmit` -> Exit `0`
  - `Set-Location frontend; npx eslint .` -> Exit `0`
  - `Set-Location frontend; $env:EXPO_NO_TELEMETRY="1"; npx expo export --platform web` -> `Exported: dist`
