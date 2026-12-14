# System Architecture — Athletic_360

## Repository State & Layout

- **Infrastructure (`/`):** `docker-compose.yml` (PostgreSQL 16, Redis 7, FastAPI `backend`, optional `--profile web` Expo Web dev container), `.env.example`
- **Backend (`backend/`):** FastAPI modular monolith (`app/core/`, `app/api/`, `app/modules/`), SQLAlchemy 2.x, Alembic, Pydantic v2, Redis, Pytest + Ruff
- **Frontend (`frontend/`):** Unified React Native + Expo + Expo Router (`src/app/`) app targeting **Expo Web, iOS, and Android**, TypeScript (`strict`), `src/theme/` StyleSheet tokens, TanStack Query + Zustand, Jest (`jest-expo`) + `@testing-library/react-native`

## Target Technology Stack

- **Unified Frontend (`frontend/`):** React Native, Expo, Expo Router (`src/app/`), TypeScript (`strict`), Zustand (auth/UI state), TanStack Query (server state & caching), `@expo/vector-icons`, `expo-secure-store` (native refresh tokens), `expo-web-browser`, `expo-linking`, Jest (`jest-expo`) + `@testing-library/react-native`
- **Backend / API (`backend/`):** Python 3.12+, FastAPI, Uvicorn, Pydantic v2 (`pydantic-settings`), `uv`
- **Database / Migrations:** PostgreSQL 16 (`psycopg[binary]`), SQLAlchemy 2.x (`BaseModel` with UUID `id`, `created_at`, `updated_at`, `deleted_at`, `is_deleted`), Alembic
- **Cache, Real-Time & Async Jobs:** Redis 7 (rate limiting, cache, WebSocket pub/sub fan-out), WebSockets (live match scoring channel), Celery + Redis *(planned for Release 2 notifications/aggregations)*, S3-compatible object storage *(planned for Phase 3 media uploads)*
- **Authentication & Security Patterns:** Short-lived JWT access tokens (`PyJWT`) in memory, Argon2id password hashing (`argon2-cffi`), rotating HMAC-SHA256 refresh tokens (`expo-secure-store` on iOS/Android; `HttpOnly; Secure; SameSite=Lax` cookies on Expo Web), keyed HMAC-SHA256 audit pseudonyms, strict server-side validation (`ConfigDict(extra="forbid")`), redacting structured JSON logging
- **Testing & Quality:** Pytest + Ruff (`backend/`), Jest (`jest-expo`) + ESLint + `tsc --noEmit` + `npx expo export --platform web` (`frontend/`)

## Modular Monolith Conventions (`backend/app/`)

- `app/core/`: Settings & production safety guardrails, database engine/session/`BaseModel`, Redis client lifecycle, redacting structured JSON logger, crypto/security helpers, strict base schemas (`extra="forbid"`).
- `app/api/v1/`: Versioned API router aggregating module routers.
- `app/modules/<domain>/`: Self-contained domain modules (`models.py`, `schemas.py`, `service.py`, `router.py`) depending only on `app.core.*`, `app.modules.authz`, and `app.modules.audit`.
  - Phase 0 module initialized: `app/modules/sports_engine/` (registry foundation for `FR-0001`–`FR-0004`).
  - Phase 1–3 onboarding & hierarchy modules implemented: `app/modules/auth/` (Argon2id signup with 2-minute SMTP email OTP, email + password JWT login, row-locked rotating refresh sessions), `app/modules/authz/` (RBAC roles, subtree/ancestor scope resolution), `app/modules/audit/` (`AuditLog`, `VerificationDecision`), `app/modules/organizations/` (36 seeded States, configurable `OrganizationType` levels, verified directory & hierarchy validation), `app/modules/profiles/` (`AthleteProfile` Rollball fields + minor safeguarding, `CoachProfile`, Association submission/resubmission, hierarchical approval queue).
  - `app/core/email.py` & `app/core/rate_limit.py`: Real SMTP email sender (`SmtpEmailSender`) configured via `.env` and Redis fixed-window rate limiter; `app/scripts/seed_super_admin.py` for idempotent Super Admin seeding.

## Unified Frontend Conventions (`frontend/src/`)

- `src/app/`: Expo Router layouts & route groups (`(auth)/login.tsx`, `signup.tsx`, `verify-otp.tsx`; `(protected)/_layout.tsx`, `profile.tsx`, `approvals.tsx`, `dashboard.tsx`)
- `src/theme/`: Unified design tokens (`colors`, `spacing`, `radii`, `typography`, `shadows`) + `ThemeProvider` / `useTheme()` + responsive breakpoints
- `src/lib/`: Env validation (`env.ts`), OpenAPI-aligned domain types (`types.ts`), TanStack `QueryClient`, API client (`apiClient.ts` with timeout + single-flight `401` refresh lock), platform-aware token storage (`tokenStorage.native.ts` vs `tokenStorage.web.ts`)
- `src/stores/`: Zustand global stores (`authStore.ts`) with root session hydration (`hydrateSessionOnce`), generation guards against async logout/re-login races, and cross-user `queryClient` isolation
- `src/components/`: Responsive `AppShell` (desktop web sidebar + mobile bottom/top chrome) and themed accessible UI primitives (`Button`, `Card`, `Badge`, `ScreenContainer`, `TextField`, `SelectField`, `OtpCountdown`)

## Architecture Change Log

| Date | Change | Approved Plan | Notes |
| :--- | :--- | :--- | :--- |
| Initial | Initialized AI coding workflow template & target stack docs | Setup | Template only |
| 2026-12-07 | Scaffolded Athletic_360 Phase 0 foundation (`docker-compose.yml`, `backend/`, `frontend/` unified Expo Web+Mobile + `src/theme/`) | User direct build request | Foundation architecture + health/sports endpoints + theme/shell |
| 2026-12-11 | Implemented signup/login with Argon2id + 2-minute SMTP email OTP (signup verification), email+password JWT login with persistent Zustand/refresh hydration, Rollball Player/Coach/Association profile onboarding, and hierarchical approval queue (`club/district -> state -> national -> international -> super_admin`) | `docs/handoffs/auth-otp-profile-hierarchy/PLAN.md` | Migration `0002`, `auth`/`authz`/`audit`/`organizations`/`profiles`, Expo `(auth)` + `(protected)` flows (`16/16` pytest, `11/11` jest) |
