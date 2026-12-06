# Athletic_360 — Phased Build Playbook, Sub-Phase Checks & Prompt Sequence

> **Source baseline:** Athletic_360 Sports Management Platform PRD (v0.1, Rollball-first, Multi-sport-ready, Web + Mobile) mapped onto the repository's 9-step agent lifecycle ([docs/WORKFLOW.md](WORKFLOW.md)).
>
> **Chosen Architecture (Unified Cross-Platform Frontend):**
> - **`backend/`:** FastAPI + Python 3.12+ + SQLAlchemy 2 + Pydantic v2 + Alembic + PostgreSQL 16 + Redis (cache, rate-limit, WebSocket pub/sub) + WebSockets + Celery/Redis (background jobs) + S3-compatible storage.
> - **`frontend/`:** **Single Unified Expo app (iOS + Android + Expo Web)** using Expo Router (`src/app/`), TypeScript (`strict`), TanStack Query + Zustand, and unified **`src/theme/` StyleSheet tokens** (`colors`, `spacing`, `radii`, `typography`, `shadows`) with responsive layouts (sidebar on wide web viewports, bottom tabs on mobile) and optional `*.web.tsx` overrides for desktop data tables.
> - **Platform-Aware Auth Boundary:** Access tokens stay in memory on all platforms; refresh tokens use `expo-secure-store` on iOS/Android and `HttpOnly; Secure; SameSite=Lax` cookies on Expo Web (never `localStorage` or `AsyncStorage`).
>
> **Release Boundaries (PRD §3.2):**
> - **Release 1 (Operational Rollball MVP):** Phases 0–6 + `FR-0701` (match-derived baseline stats) + Acceptance Criteria `AC-01`–`AC-14`
> - **Release 2 (Athlete Ecosystem):** Phases 7–8 (`FR-0702`–`FR-0806`)
> - **Release 3 (Intelligent Multi-Sport Platform):** Phase 9 (`FR-0901`–`FR-0905`)

---

## 1. Required Changes to Your Current Workflow & Repository Docs

Because we are using **Expo Web + iOS + Android** in `frontend/`, your existing `backend/` + `frontend/` directory layout already fits! However, the template docs still have `TBD` placeholders and are missing Redis, WebSockets, TanStack Query, Expo Web auth/export rules, and sub-phase gates.

Apply these updates in **Prompt 0 (`P0.0-WF`)**:

| File | Current State | Required Change for Athletic_360 |
| :--- | :--- | :--- |
| [AGENTS.md](../AGENTS.md) | Says `New Project (product details TBD)` | Rename to **Athletic_360**; document Expo Web `HttpOnly` cookie refresh-token rule alongside `expo-secure-store` for native mobile; add minor-athlete safeguarding (`PRD §13.2`) and Rollball rulebook gate (`PRD §9.3`). |
| [docs/PRODUCT.md](PRODUCT.md) | All `TBD` | Populate with Athletic_360 vision, 3 pillars, 9 personas/RBAC roles, Rollball-first multi-sport model, Release 1/2/3 boundaries, and Open Decisions tracker (`OD-01`–`OD-15`). |
| [docs/ARCHITECTURE.md](ARCHITECTURE.md) | Missing Expo Web target, TanStack Query, Redis, WebSockets, Celery, S3, OpenAPI client gen | Add Expo Web (`npx expo export --platform web`, responsive sidebar/mobile layouts, `*.web.tsx` overrides), `TanStack Query`, `Redis`, `WebSockets`, `Celery + Redis`, `S3-compatible` storage, OpenAPI typed client generation, and platform-aware refresh token transport. |
| [docs/WORKFLOW.md](WORKFLOW.md) | Feature-level 9-step loop only (`docs/handoffs/<feature-slug>/`) | Add **Sub-Phase Checkpoints** (`P<phase>.<subphase>-BE/FE/INT`), **OpenAPI Contract Sync Gate** (Backend sub-phase exports `openapi.json` + passes tests before `FE` starts), and **Stakeholder Pre-Gates** (`OD-01`–`OD-15` & Rollball rulebook sign-off before Phase 5/6). |
| [docs/ROADMAP.md](ROADMAP.md) | Generic 3-row backlog | Replace with Athletic_360 Phases 0–9 + sub-phase status table tracking `BE`, `FE` (Web + Mobile), and `INT` independently. |
| [README.md](../README.md) | Says `New Project` | Update project title, Athletic_360 summary, `backend/` + `frontend/` (Web + iOS + Android) layout, and quickstart links. |
| [.agents/agents/developer.md](../.agents/agents/developer.md) | No WebSocket/Redis/Expo Web notes | Add Expo Web responsive + `*.web.tsx` conventions, `src/theme/` token discipline, and `HttpOnly` cookie vs `SecureStore` boundary. |
| [.agents/agents/tester.md](../.agents/agents/tester.md) | Missing Expo Web build/test checks | Add `npx expo export --platform web` verification, responsive web/mobile component tests, and WebSocket/idempotency test expectations. |

---

## 2. How to Execute Prompts One by One

Every prompt in Section 4 runs cleanly through your workflow ([docs/WORKFLOW.md](WORKFLOW.md)):

1. **You send one prompt** from the sequence below.
2. **Plan & Gate (`planner`):** Reads `AGENTS.md`, `docs/PRODUCT.md`, `docs/ARCHITECTURE.md`, and writes `docs/handoffs/<subphase-id>/PLAN.md`. **Stops for your approval (Step 3).**
3. **Implement (`developer`):** Executes only the approved sub-phase scope cleanly (`karpathy-coding-principles`).
4. **Verify (`tester`):** Runs the **Sub-Phase Check** commands and writes `docs/handoffs/<subphase-id>/TEST_REPORT.md`.
5. **Audit (`reviewer`):** Checks security, RBAC/scope isolation, PII, and code quality; writes `docs/handoffs/<subphase-id>/REVIEW.md`.
6. **Close (`documenter`):** Updates `docs/ROADMAP.md` & `docs/ARCHITECTURE.md` once checks pass, then you give final sign-off (Step 9) before sending the next prompt.

---

## 3. Master Phase & Sub-Phase Map

| Phase | Sub-Phase ID | Track | PRD Scope | Sub-Phase Check Focus |
| :--- | :--- | :--- | :--- | :--- |
| **Pre** | `P0.0-WF` | Docs & Workflow | Workflow + PRD baseline | Docs aligned to Athletic_360 + Expo Web; `OD-01`–`OD-15` logged |
| **0** | `P0.1-ARC` | Architecture & Specs | §18.1 artifacts, `FR-0001`–`0005` | RBAC matrix, ER diagram, API/WS conventions, Rollball spec template |
| **0** | `P0.2-BE` | Backend | `FR-0001`–`0005` | FastAPI + Postgres + Redis + Docker + sports/roles/policies seed |
| **0** | `P0.3-FE` | Frontend (Web+Mob) | §6.1, §6.2, §11.1 | Expo Router + TanStack Query + Zustand + `src/theme/` + responsive shell + OpenAPI client |
| **1** | `P1.1-BE` | Backend | `FR-0101`–`0103` | Auth, Argon2id, JWT + rotating refresh (`SecureStore` JSON & Web `HttpOnly` cookie), OTP, rate limit |
| **1** | `P1.2-BE` | Backend | `FR-0104`–`0108` | Multi-role assignments, context switching, RBAC scope guards, audit logs |
| **1** | `P1.3-FE` | Frontend (Web+Mob) | `FR-0101`–`0108` | Auth flows, platform auth adapter, role/org switcher, user status admin view |
| **1** | `P1.4-INT` | Integration Check | `AC-01`, `AC-02` | E2E multi-role auth + Web/Mobile token & negative permission tests |
| **2** | `P2.1-BE` | Backend | `FR-0201`–`0206` | Org registration, dynamic hierarchy, verification, staff & scope isolation |
| **2** | `P2.2-BE` | Backend *(P1)* | `FR-0207`–`0208` | Org directory & scoped membership/event reports |
| **2** | `P2.3-FE` | Frontend (Web+Mob) | `FR-0201`–`0208` | Responsive org workspace (reviewer queue, hierarchy tree, staff) + mobile org screens |
| **2** | `P2.4-INT` | Integration Check | `AC-03`, `AC-04` | Cross-org isolation + approval flow verification on Web & Mobile |
| **3** | `P3.1-BE` | Backend | `FR-0301`–`0307`, §13.2 | Player/Coach/Physio profiles, career history, achievements, visibility, minor consent |
| **3** | `P3.2-BE` | Backend *(P1)* | `FR-0308`–`0309` | Profile claim workflow + S3 presigned media/doc upload & moderation |
| **3** | `P3.3-FE` | Frontend (Web+Mob) | `FR-0301`–`0309` | Profile onboarding/views (`Self-Reported` vs `Verified`), visibility toggles, verification & moderation queues |
| **3** | `P3.4-INT` | Integration Check | `AC-05`, `AC-06` | Verified vs self-reported badges + field visibility & minor privacy checks |
| **4** | `P4.1-BE` | Backend | `FR-0401`–`0405` | Teams, rosters, invites/join requests with consent, coach/physio assignment, history |
| **4** | `P4.2-BE` | Backend *(P1)* | `FR-0406`–`0407` | Transfers/releases with authority approvals & team profiles |
| **4** | `P4.3-FE` | Frontend (Web+Mob) | `FR-0401`–`0407` | Responsive Club workspace (teams, roster table, staff, transfers) + mobile invite/join flows |
| **4** | `P4.4-INT` | Integration Check | `AC-07` | Historical roster preservation & player consent checks |
| **5** | `P5.1-BE` | Backend | `FR-0501`–`0507` | Events/tournaments, categories, eligibility, registrations, fixtures, publication |
| **5** | `P5.2-BE` | Backend *(P1)* | `FR-0508`–`0509` | Fee payments/reconciliation & tournament announcements |
| **5** | `P5.3-FE` | Frontend (Web+Mob) | `FR-0501`–`0509` | Tournament ops workspace (setup, review queue, fixtures) + mobile registration & schedule viewer |
| **5** | `P5.4-INT` | Integration Check | `AC-08` | End-to-end Rollball tournament registration -> fixtures -> publication |
| **6** | `P6.1-BE` | Backend | `FR-0601`–`0608`, `FR-0701` | Match setup, Rollball rules adapter, idempotent event ledger, corrections, finalization, P0 stats |
| **6** | `P6.2-BE` | Backend | `FR-0604`, `FR-0609`–`0610` | WebSocket live channel + Redis pub/sub, reconnect snapshot, offline sync *(P1)*, timeline |
| **6** | `P6.3-FE` | Frontend (Web+Mob) | `FR-0601`–`0610` | Shared Scoring Console / Scorer Mode + Live Match Centre (WebSocket + offline queue if enabled) |
| **6** | `P6.4-INT` | Pilot Hardening | `AC-09`–`AC-14` | <2s live latency, reconnect/idempotency load test, security audit, backups, Rollball pilot E2E |
| **7** | `P7.1-BE` | Backend *(Rel 2)* | `FR-0702`–`0706` | Career/tournament stat aggregation, ranking engine, achievement review, certificates |
| **7** | `P7.2-FE` | Frontend *(Rel 2)* | `FR-0702`–`FR-0706` | Leaderboards, career stats, achievement reviewer queue, certificate download |
| **7** | `P7.3-INT` | Check *(Rel 2)* | PRD p.18 Data Rule | Verify self-reported vs match-derived stat separation & formula reproducibility |
| **8** | `P8.1-BE` | Backend *(Rel 2)* | `FR-0801`–`0806` | Search, public visibility endpoints, follow/connect, moderated reviews, FCM/APNs notifications |
| **8** | `P8.2-FE` | Frontend *(Rel 2)* | `FR-0801`–`0806` | Public discovery/search, shareable profile/event views, follow, reviews/moderation, notifications |
| **8** | `P8.3-INT` | Check *(Rel 2)* | §13.2–13.3 | Public privacy leak tests & review moderation audit |
| **9** | `P9.1-BE` | Backend *(Rel 3)* | `FR-0901`–`0905` | Second-sport adapter validation + privacy-safe AI summaries/training suggestions |
| **9** | `P9.2-FE` | Frontend *(Rel 3)* | `FR-0901`–`0905` | Admin sport config/activation UI, multi-sport switcher, AI insights & non-medical disclaimers |
| **9** | `P9.3-INT` | Check *(Rel 3)* | Phase 9 Exit | Second-sport dry run + AI PII/safety verification |

---

## 4. Sequential Build Prompts & Sub-Phase Checklists

---

### Pre-Build — Workflow & Repo Alignment (`P0.0-WF`)

- **Goal:** Update all repo docs and agent rules for **Athletic_360** using `backend/` + unified `frontend/` (Expo Web + iOS + Android with `src/theme/` StyleSheet tokens).
- **Sub-Phase Check (`P0.0-WF`):**
  - [ ] `AGENTS.md`, `README.md`, `docs/PRODUCT.md`, `docs/ARCHITECTURE.md`, `docs/WORKFLOW.md`, `docs/ROADMAP.md` reflect Athletic_360 + Expo Web (no stale `New Project` / `TBD` placeholders for known PRD items).
  - [ ] Open Decisions `OD-01`–`OD-15` from PRD §16 are tracked in `docs/PRODUCT.md` with clear phase gates.
  - [ ] `.agents/agents/developer.md` and `.agents/agents/tester.md` include Expo Web (`expo export --platform web`), responsive web/mobile checks, and Redis/WebSocket notes.

#### Prompt 0 (`P0.0-WF`)
> Update our repository workflow and documentation for **Athletic_360** using the attached PRD and `docs/BUILD_PLAYBOOK.md` (Section 1):
> 1. Update `AGENTS.md`, `README.md`, `docs/PRODUCT.md`, `docs/ARCHITECTURE.md`, `docs/WORKFLOW.md`, and `docs/ROADMAP.md` for **Athletic_360** with `backend/` (FastAPI + PostgreSQL + Redis + WebSockets + Celery + S3) and unified `frontend/` (Expo Router + TypeScript + TanStack Query + Zustand + `src/theme/` StyleSheet tokens targeting iOS, Android, and Expo Web).
> 2. Specify the platform-aware auth boundary in `AGENTS.md` and `docs/ARCHITECTURE.md`: access tokens in memory everywhere; refresh tokens in `expo-secure-store` on iOS/Android and `HttpOnly; Secure; SameSite=Lax` cookies on Expo Web.
> 3. Add Sub-Phase Checkpoints (`BE`/`FE`/`INT`), the OpenAPI contract sync gate, and the Open Decisions tracker (`OD-01`–`OD-15`) to `docs/WORKFLOW.md` and `docs/PRODUCT.md`.
> 4. Update `.agents/agents/developer.md` and `.agents/agents/tester.md` for Expo Web + Mobile + Redis/WebSocket checks.
> Do not scaffold application code yet.

---

### Phase 0 — Product & Technical Foundation (`FR-0001`–`FR-0005`)

#### `P0.1-ARC` — Architecture, RBAC Matrix & ER Design *(No app code)*
- **Deliverables (`docs/handoffs/P0.1-ARC/`):**
  - `RBAC_MATRIX.md`: All 9 PRD roles + org/team/tournament/match scopes (`PRD §4.2`, `§18.1`).
  - `DATA_MODEL.md`: All 10 conceptual domains (`PRD §10`), soft-delete/audit columns, `VerificationStatus`.
  - `API_CONVENTIONS.md`: REST conventions, idempotency keys, cookie vs mobile-token auth negotiation, WebSocket event envelope, OpenAPI client generation flow.
  - `ROLLBALL_RULES_SPEC.md`: Template capturing exact items stakeholders must sign off before Phase 6 (`OD-02`, `FR-0004`).
- **Check:**
  - [ ] Every entity in PRD §10 and every role in PRD §4.2 is mapped with ownership/scope rules.
  - [ ] No hardcoded 5-level org constraint (dynamic parent-child types per `FR-0002`).

##### Prompt 1 (`P0.1-ARC`)
> Act as `planner` (using `architecture-analysis`). Produce the Phase 0 architecture artifacts in `docs/handoffs/P0.1-ARC/`:
> 1. `RBAC_MATRIX.md`: Role & Permission Matrix covering all 9 PRD roles with org, team, tournament, and match resource scopes (`FR-0003`, `PRD §4.2–4.3`).
> 2. `DATA_MODEL.md`: Conceptual-to-Relational ER & Domain Model covering all 10 PRD §10 domains, soft-delete/audit rules, and `VerificationStatus` (`FR-0005`).
> 3. `API_CONVENTIONS.md`: REST pagination/error envelope, idempotency keys, platform-aware auth transport (`HttpOnly` cookie on Expo Web vs JSON/SecureStore on Mobile), WebSocket envelope (`PRD §11.3–11.4`), and OpenAPI typed client generation plan.
> 4. `ROLLBALL_RULES_SPEC.md`: Rollball Rulebook Placeholder Spec capturing what stakeholders must sign off before Phase 6 (`OD-02`, `FR-0004`).
> Do not write application code yet. Pause for my review and approval.

---

#### `P0.2-BE` — Backend Foundation & Core Registries
- **Track:** Backend (`backend/`)
- **PRD Scope:** `FR-0001` (Sport registry), `FR-0002` (Org types), `FR-0003` (Role catalogue), `FR-0004` (RuleSet config skeleton), `FR-0005` (Verification policy states).
- **Deliverables:** `uv` project, FastAPI app factory, `pydantic-settings`, CORS configured for Expo Web credentials, Docker Compose (`postgres:16` + `redis:7` + `api`), SQLAlchemy 2 `BaseModel` (`id`, `created_at`, `updated_at`, `deleted_at`, `is_deleted`), Alembic setup, redacting JSON logger, `/health` & `/ready` (checks Postgres + Redis), initial migration + seed script for Rollball (`is_active=True`), configurable `OrganizationType`, `Role` catalogue, and `SportRuleSet` skeleton.
- **Check:**
  - [ ] `docker compose up -d` starts Postgres + Redis; `uv run alembic upgrade head` succeeds cleanly.
  - [ ] `GET /health` and `GET /ready` return `200 OK`; non-Rollball sports cannot be activated without config (`FR-0001`).
  - [ ] `uv run pytest`, `uv run ruff check .`, and OpenAPI export (`openapi.json`) pass with 0 errors.

##### Prompt 2 (`P0.2-BE`)
> Run the workflow for **P0.2-BE (Backend Foundation & Core Registries)**:
> 1. Plan (`planner` -> `docs/handoffs/P0.2-BE/PLAN.md`) the `backend/` modular monolith scaffold following `docs/ARCHITECTURE.md` and `docs/handoffs/P0.1-ARC/`: FastAPI, `uv`, Docker Compose (Postgres 16 + Redis 7 + API), SQLAlchemy 2 `BaseModel`, Alembic, redacting structured logger, CORS for Expo Web, `/health` & `/ready`, and `app/modules/sports_engine/` + core tables/seeds for `FR-0001`–`FR-0005`.
> 2. Pause for my approval before scaffolding. After approval, implement (`developer`), test (`tester` -> `TEST_REPORT.md`), review (`reviewer` -> `REVIEW.md`), and update `docs/ROADMAP.md` (`documenter`).

---

#### `P0.3-FE` — Unified Expo Frontend Foundation (`frontend/` — Web + iOS + Android)
- **Track:** Frontend (`frontend/`)
- **PRD Scope:** §6.1, §6.2, §11.1, §11.4
- **Deliverables:** Expo + Expo Router (`src/app/`) + TypeScript (`strict`) + TanStack Query + Zustand; unified **`src/theme/`** design tokens (`colors`, `spacing`, `radii`, `typography`, `shadows`) + responsive layout primitives (desktop web sidebar vs mobile bottom tabs, responsive container widths, `useBreakpoint` hook); typed OpenAPI client generator wired to `backend` `openapi.json`; API client with timeout, platform-aware credentials (`credentials: 'include'` on Web, Bearer header on all), and single-flight `401` refresh lock; `(auth)/`, `(protected)/`, and `(public)/` route groups + health/theme showcase screen.
- **Check:**
  - [ ] `npx tsc --noEmit`, `npx expo lint`, `npm test` (`jest-expo` + `@testing-library/react-native`), and `npx expo export --platform web` all pass.
  - [ ] Generated OpenAPI types match `backend/` `openapi.json`.
  - [ ] Layout renders cleanly at both mobile (`375px`) and desktop web (`1280px`) breakpoints.

##### Prompt 3 (`P0.3-FE`)
> Run the workflow for **P0.3-FE (Unified Expo Foundation — Web + iOS + Android)**:
> 1. Plan (`planner` -> `docs/handoffs/P0.3-FE/PLAN.md`) the `frontend/` Expo + Expo Router + TypeScript (`strict`) + TanStack Query + Zustand scaffold: unified `src/theme/` StyleSheet tokens (`colors`, `spacing`, `radii`, `typography`, `shadows`), responsive navigation shell (sidebar on desktop web, tabs on mobile), OpenAPI-generated typed client from `backend/`, API client with timeout + single-flight `401` refresh lock, `(auth)/`/`(protected)/`/`(public)/` route groups, and Zustand auth store with generation guard.
> 2. Pause for my approval. After approval, implement (`developer`), test (`tester` -> `TEST_REPORT.md`, including `npx expo export --platform web`), review (`reviewer` -> `REVIEW.md`), and update `docs/ROADMAP.md`.

---

### Phase 1 — Authentication, Identity & Access Control (`FR-0101`–`FR-0108`)

> **Pre-Gate Check:** Confirm `OD-01`/`FR-0103` (email vs phone OTP provider or dev adapter for pilot) before planning `P1.1-BE`.

#### `P1.1-BE` — Identity, Credentials, Sessions & Verification
- **Track:** Backend (`backend/app/modules/auth/`)
- **PRD Scope:** `FR-0101`, `FR-0102`, `FR-0103`
- **Deliverables:** `User`, `AccountCredential`, `Session`, `VerificationToken`, `ConsentRecord`; Argon2id hashing; short-lived JWT access + rotating HMAC-SHA256 refresh tokens with family revocation; **platform-aware refresh transport** (`HttpOnly; Secure; SameSite=Lax` cookie for Web client header/mode, JSON payload for Mobile); sign-up, sign-in, sign-out, password reset, email/phone OTP verification (pluggable provider + safe dev adapter); Redis rate limiting; `extra="forbid"` schemas.
- **Check:**
  - [ ] Reuse of a rotated refresh token revokes the entire session family.
  - [ ] Rate-limit tests pass on login/OTP/reset; logs redact passwords, tokens, OTPs, and emails.
  - [ ] Both Web cookie refresh and Mobile JSON refresh flows pass tests; OpenAPI schema updated.

##### Prompt 4 (`P1.1-BE`)
> Run the workflow for **P1.1-BE (Auth, Sessions & Verification)**:
> 1. Plan (`planner` -> `docs/handoffs/P1.1-BE/PLAN.md`) `FR-0101`–`FR-0103` in `backend/app/modules/auth/`: `User`, `AccountCredential`, `Session`, `VerificationToken`, `ConsentRecord`, Argon2id password hashing, JWT access + rotating HMAC-SHA256 refresh tokens (supporting `HttpOnly` cookie mode for Expo Web and JSON mode for Mobile), sign-up/in/out/recovery, pluggable email/phone OTP verification, and Redis rate limiting. Confirm any OTP provider assumption with me before coding, and export OpenAPI schema.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P1.2-BE` — Multi-Role Context, RBAC Scope Guards & Account Governance
- **Track:** Backend (`backend/app/modules/authz/`, `audit/`, `users/`)
- **PRD Scope:** `FR-0104`, `FR-0105`, `FR-0106`, `FR-0107`, `FR-0108`
- **Deliverables:** `UserRoleAssignment` (one person, multiple roles + resource scope), `GET /me` + active role/context switch endpoint, FastAPI RBAC + scope enforcement dependencies (`require_permission(perm, scope_resolver)`), Platform Admin account suspend/reactivate with immutable `AuditLog` / `AdminAction`, user account & privacy settings endpoints (`FR-0108`).
- **Check:**
  - [ ] A suspended user is blocked immediately on protected endpoints with actionable status message (`FR-0107`).
  - [ ] A user with Player + Coach roles receives `403` when accessing resources outside their active/assigned scope (`FR-0106`).
  - [ ] Every admin status change writes an immutable `AuditLog` with actor + timestamp + reason.

##### Prompt 5 (`P1.2-BE`)
> Run the workflow for **P1.2-BE (Multi-Role RBAC, Context Switching & Account Settings)**:
> 1. Plan (`planner` -> `docs/handoffs/P1.2-BE/PLAN.md`) `FR-0104`–`FR-0108`: `UserRoleAssignment`, active role/org context switching, backend permission & scope enforcement dependencies, Platform Admin suspend/reactivate with immutable `AuditLog`, and user account/privacy settings endpoints. Export updated OpenAPI schema.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P1.3-FE` — Unified Auth, Context Switcher & Account Governance UI
- **Track:** Frontend (`frontend/` — Expo Web + iOS + Android)
- **PRD Scope:** `FR-0101`–`FR-0108`, §6.1, §6.2
- **Deliverables:** Sign-up, sign-in, OTP verification, forgot/reset password screens; platform token adapter (`tokenStorage.native.ts` via `expo-secure-store` vs `tokenStorage.web.ts` relying on `HttpOnly` cookie + in-memory access token); persistent Role & Organization Context Switcher (header/drawer); route guards by active role; Account & Privacy Settings screen; Platform Admin user status table/list (`suspend`/`reactivate` with reason modal).
- **Check:**
  - [ ] Access token stays in memory only; `AsyncStorage`/`localStorage` never stores tokens.
  - [ ] Rapid logout -> login or role/org switch clears/resets TanStack Query cache & Zustand state cleanly.
  - [ ] `tsc --noEmit`, `expo lint`, `npm test`, and `npx expo export --platform web` pass.

##### Prompt 6 (`P1.3-FE`)
> Run the workflow for **P1.3-FE (Unified Auth, Role Context Switcher & Admin User UI)**:
> 1. Plan (`planner` -> `docs/handoffs/P1.3-FE/PLAN.md`) `FR-0101`–`FR-0108` in `frontend/`: auth & OTP screens, platform-specific token adapters (`expo-secure-store` on native, `HttpOnly` cookie flow on Web, memory access token everywhere), active Role/Org Context Switcher in the responsive navigation shell, account/privacy settings, and Platform Admin user status console.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P1.4-INT` — Phase 1 Exit & Acceptance Check (`AC-01`, `AC-02`)
- **Check:**
  - [ ] `AC-01`: Person registers, verifies, signs in, signs out, and recovers access on both Expo Web and Mobile.
  - [ ] `AC-02`: Single account holds multiple roles (e.g., Player + Club Admin) and switches context without duplicate users; backend rejects unauthorized cross-role/cross-scope requests.

##### Prompt 7 (`P1.4-INT`)
> Run `tester` and `reviewer` for **P1.4-INT (Phase 1 Exit Check)**: verify `AC-01` and `AC-02` end-to-end across `backend/` and `frontend/` (both Expo Web and native test targets), confirm zero token leaks to `AsyncStorage`/`localStorage`, write `TEST_REPORT.md` and `REVIEW.md` in `docs/handoffs/P1.4-INT/`, and update `docs/ROADMAP.md`.

---

### Phase 2 — Organization & Federation Governance (`FR-0201`–`FR-0208`)

> **Pre-Gate Check:** Confirm `OD-01`, `OD-03`, `OD-04` (pilot org types & required registration docs).

#### `P2.1-BE` — Organization Lifecycle, Hierarchy, Verification & Scope Isolation
- **Track:** Backend (`backend/app/modules/organizations/`)
- **PRD Scope:** `FR-0201`–`FR-0206`
- **Deliverables:** `Organization`, `OrganizationRelationship` (configurable parent-child graph, no fixed 5-level constraint), `OrganizationStaff`, `OrganizationVerification`; org application submission + document metadata (`FR-0201`–`FR-0202`); parent/platform review workflow (`approve` / `reject` / `request_info` with reason & `AuditLog`, `FR-0204`); org staff invites & scoped permissions (`FR-0205`); strict scope isolation (`FR-0206`).
- **Check:**
  - [ ] Unverified org cannot run official tournaments or manage subordinate orgs.
  - [ ] Org A admin receives `403` when reading/mutating Org B's private/staff records (`FR-0206`).
  - [ ] Approval/rejection creates `OrganizationVerification` + `AuditLog` entries.

##### Prompt 8 (`P2.1-BE`)
> Run the workflow for **P2.1-BE (Organization Governance & Scope Isolation)**:
> 1. Plan (`planner` -> `docs/handoffs/P2.1-BE/PLAN.md`) `FR-0201`–`FR-0206` in `backend/app/modules/organizations/`: org registration & profile, configurable parent-child hierarchy, verification review workflow (`approve`/`reject`/`request_info`), scoped staff invites/permissions, and strict cross-org isolation tests. Export OpenAPI schema.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P2.2-BE` — Organization Directory & Scoped Reporting *(P1)*
- **Track:** Backend (`backend/app/modules/organizations/`)
- **PRD Scope:** `FR-0207`, `FR-0208`
- **Deliverables:** Public/authorized organization directory with filters (type, sport, location, verification status) respecting visibility settings; scoped admin summary report (subordinate org counts, active staff, members, events).
- **Check:**
  - [ ] Directory hides unverified/private fields from public callers.
  - [ ] Scoped report aggregates only the caller's authorized org subtree.

##### Prompt 9 (`P2.2-BE`)
> Run the workflow for **P2.2-BE (Org Directory & Scoped Reporting)**:
> 1. Plan (`planner` -> `docs/handoffs/P2.2-BE/PLAN.md`) `FR-0207`–`FR-0208`: filtered organization directory respecting visibility/verification status, and scoped membership/event reporting for authorized org admins. Export OpenAPI schema.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P2.3-FE` — Unified Organization, Federation & Verification Workspace
- **Track:** Frontend (`frontend/` — Expo Web + iOS + Android)
- **PRD Scope:** `FR-0201`–`FR-0208`, §6.1, §6.2
- **Deliverables:** Org registration form & application status view; Platform/Federation verification review queue (desktop table layout on wide screens, cards on mobile); configurable parent-child hierarchy tree; org profile editor & staff permission manager; scoped dashboard summary & organization directory screen.
- **Check:**
  - [ ] Reviewer can approve/reject/return an org application and see updated status/audit history.
  - [ ] Switching org context updates hierarchy tree & staff list cleanly; `tsc`, `lint`, Jest, and Web export pass.

##### Prompt 10 (`P2.3-FE`)
> Run the workflow for **P2.3-FE (Unified Organization & Federation Workspace)**:
> 1. Plan (`planner` -> `docs/handoffs/P2.3-FE/PLAN.md`) responsive `frontend/` screens for `FR-0201`–`FR-0208`: org registration & status view, reviewer verification queue, configurable org hierarchy tree, staff invite/permission manager, scoped summary dashboard, and directory view (desktop table/tree on Web, clean cards on Mobile, unified `src/theme/`).
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P2.4-INT` — Phase 2 Exit & Acceptance Check (`AC-03`, `AC-04`)
- **Check:**
  - [ ] `AC-03`: Org representative submits org application -> authorized reviewer approves/rejects/requests info end-to-end.
  - [ ] `AC-04`: Configured federation-to-club hierarchy operates cleanly and prevents unauthorized cross-org access.

##### Prompt 11 (`P2.4-INT`)
> Run `tester` and `reviewer` for **P2.4-INT (Phase 2 Exit Check)**: verify `AC-03` and `AC-04` across `backend/` and `frontend/` (Web + Mobile), confirm cross-org isolation tests pass, write `TEST_REPORT.md` and `REVIEW.md` in `docs/handoffs/P2.4-INT/`, and update `docs/ROADMAP.md`.

---

### Phase 3 — Athlete & Professional Management (`FR-0301`–`FR-0309`)

> **Pre-Gate Check:** Confirm `OD-04` (mandatory player/coach/physio fields) & `OD-05` (age groups & minor/under-18 parent consent rules per `PRD §13.2`).

#### `P3.1-BE` — Player, Coach & Physio Profiles, Achievements & Visibility
- **Track:** Backend (`backend/app/modules/professionals/`)
- **PRD Scope:** `FR-0301`–`FR-0307`, §13.2
- **Deliverables:** `AthleteProfile`, `CoachProfile`, `PhysioProfile`, `Qualification`, `CareerAffiliation`, `Achievement`, `AchievementEvidence`, `VerificationDecision`; field-level visibility settings (`public` / `organizations_only` / `private` with sensitive fields private by default); self-reported vs pending vs verified status lifecycle (`FR-0304`); minor/under-18 consent flag & safeguarding guardrails.
- **Check:**
  - [ ] Self-reported achievements cannot be returned as `verified` without an authorized `VerificationDecision`.
  - [ ] Public/other-user reads omit fields restricted by visibility settings or minor safeguarding rules.

##### Prompt 12 (`P3.1-BE`)
> Run the workflow for **P3.1-BE (Athlete, Coach & Physio Profiles)**:
> 1. Plan (`planner` -> `docs/handoffs/P3.1-BE/PLAN.md`) `FR-0301`–`FR-0307` and `PRD §13.2` in `backend/app/modules/professionals/`: Player/Coach/Physio profiles, career affiliations, achievement claims & verification status lifecycle, field-level visibility enforcement, and minor/under-18 consent safeguards. Confirm `OD-04`/`OD-05` defaults if needed, then export OpenAPI schema.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P3.2-BE` — Profile Claims & S3 Media/Document Uploads *(P1)*
- **Track:** Backend (`backend/app/modules/professionals/`, `media/`)
- **PRD Scope:** `FR-0308`, `FR-0309`
- **Deliverables:** `MediaAsset` with S3-compatible presigned upload/download URLs, MIME/size validation, moderation status/actions, and profile ownership claim request + verification workflow (`FR-0308`).
- **Check:**
  - [ ] Disallowed MIME types or oversized payloads are rejected; unmoderated/private documents are never exposed via public URLs.
  - [ ] Duplicate/unauthorized profile claims require reviewer approval before ownership transfer.

##### Prompt 13 (`P3.2-BE`)
> Run the workflow for **P3.2-BE (Profile Claims & Media Uploads)**:
> 1. Plan (`planner` -> `docs/handoffs/P3.2-BE/PLAN.md`) `FR-0308`–`FR-0309`: profile claim & verification workflow and S3-compatible presigned `MediaAsset` upload/validation/moderation endpoints. Export OpenAPI schema.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P3.3-FE` — Unified Profiles, Verification Queues & Visibility Controls
- **Track:** Frontend (`frontend/` — Expo Web + iOS + Android)
- **PRD Scope:** `FR-0301`–`FR-0309`, §6.1, §6.2
- **Deliverables:** Player/Coach/Physio profile onboarding & edit flows; career history timeline; achievement claim & evidence upload (cross-platform picker); clear `Self-Reported` vs `Pending` vs `Verified` badge component; field-level visibility toggles + public preview; org/admin achievement verification queue, profile claim review, and media moderation screen.
- **Check:**
  - [ ] UI renders only fields allowed by profile visibility & viewer role; verification badges clearly distinguish self-reported vs verified.
  - [ ] `tsc`, `expo lint`, Jest, and Web export pass.

##### Prompt 14 (`P3.3-FE`)
> Run the workflow for **P3.3-FE (Unified Profiles, Visibility & Verification Queues)**:
> 1. Plan (`planner` -> `docs/handoffs/P3.3-FE/PLAN.md`) `frontend/` screens for `FR-0301`–`FR-0309`: Player/Coach/Physio onboarding & profile pages, career timeline, achievement claim & cross-platform file upload, `Self-Reported`/`Pending`/`Verified` badges, visibility controls, and admin verification/claim/media moderation queues.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P3.4-INT` — Phase 3 Exit & Acceptance Check (`AC-05`, `AC-06`)
- **Check:**
  - [ ] `AC-05`: Player creates Rollball profile, submits affiliation & achievement claim, verification status displays accurately.
  - [ ] `AC-06`: Coach & Physio create professional profiles with qualifications/experience; field privacy enforced end-to-end.

##### Prompt 15 (`P3.4-INT`)
> Run `tester` and `reviewer` for **P3.4-INT (Phase 3 Exit Check)**: verify `AC-05`, `AC-06`, and field-level privacy/minor consent boundaries across `backend/` and `frontend/` (Web + Mobile), save `TEST_REPORT.md` and `REVIEW.md` in `docs/handoffs/P3.4-INT/`, and update `docs/ROADMAP.md`.

---

### Phase 4 — Team & Club Management (`FR-0401`–`FR-0407`)

> **Pre-Gate Check:** Confirm `OD-06` (concurrent multi-club registration & transfer/NOC rules).

#### `P4.1-BE` — Teams, Rosters, Invitations/Consent & Membership History
- **Track:** Backend (`backend/app/modules/teams/`)
- **PRD Scope:** `FR-0401`–`FR-0405`
- **Deliverables:** `Team`, `TeamSeason`, `TeamMember`, `TeamStaffAssignment`, `MembershipRequest`; team creation tied to sport + category + season (`FR-0401`); roster add/invite/join-request with player/guardian consent (`FR-0402`–`FR-0403`); coach/physio assignment (`FR-0404`); non-destructive membership history with effective start/end dates & approval audit (`FR-0405`, `PRD §5.2`).
- **Check:**
  - [ ] Removing or moving a player closes their historical `TeamMember` record with `end_date` rather than deleting history.
  - [ ] Player cannot be force-added to an active roster without accepted consent (or guardian approval for minors).

##### Prompt 16 (`P4.1-BE`)
> Run the workflow for **P4.1-BE (Teams, Rosters, Consent & Membership History)**:
> 1. Plan (`planner` -> `docs/handoffs/P4.1-BE/PLAN.md`) `FR-0401`–`FR-0405` in `backend/app/modules/teams/`: team/season creation, roster invites & join requests with player/guardian consent, coach/physio assignment, and non-destructive membership history. Confirm `OD-06` rules if needed and export OpenAPI schema.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P4.2-BE` — Transfers & Team Profiles *(P1)*
- **Track:** Backend (`backend/app/modules/teams/`)
- **PRD Scope:** `FR-0406`, `FR-0407`
- **Deliverables:** `TransferRequest` workflow (release by origin club + approval by authority where configured + acceptance) and Team Profile endpoint (roster visibility toggle, team achievements, competition history).
- **Check:**
  - [ ] Transfer updates membership history atomically (`old ended`, `new started`) only after required approvals.

##### Prompt 17 (`P4.2-BE`)
> Run the workflow for **P4.2-BE (Transfers & Team Profiles)**:
> 1. Plan (`planner` -> `docs/handoffs/P4.2-BE/PLAN.md`) `FR-0406`–`FR-0407`: `TransferRequest` release/approval state machine and team profile endpoints with roster visibility controls. Export OpenAPI schema.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P4.3-FE` — Unified Club Workspace, Rosters & Player Consent Flows
- **Track:** Frontend (`frontend/` — Expo Web + iOS + Android)
- **PRD Scope:** `FR-0401`–`FR-0407`, §6.1, §6.2
- **Deliverables:** Club/Academy workspace (team creation, roster table/cards, invite player / approve join requests, assign coach/physio staff, historical roster timeline, transfer management); Player invitation accept/decline & join-request screens; Coach/Physio assigned teams view; Team profile screen.
- **Check:**
  - [ ] Pending consent vs active vs historical members display clearly; player accept/decline updates career affiliation immediately.

##### Prompt 18 (`P4.3-FE`)
> Run the workflow for **P4.3-FE (Unified Club, Team & Roster Flows)**:
> 1. Plan (`planner` -> `docs/handoffs/P4.3-FE/PLAN.md`) `frontend/` screens for `FR-0401`–`FR-0407`: Club/Academy team & roster workspace, player invitation consent & join-request flows, coach/physio assignments, historical roster timeline, transfers, and team profiles.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P4.4-INT` — Phase 4 Exit & Acceptance Check (`AC-07`)
- **Check:**
  - [ ] `AC-07`: Club creates team, invites/adds players (with consent), assigns coach/physio, and preserves historical roster changes across Web + Mobile.

##### Prompt 19 (`P4.4-INT`)
> Run `tester` and `reviewer` for **P4.4-INT (Phase 4 Exit Check)**: verify `AC-07` end-to-end across `backend/` and `frontend/` (Web + Mobile), confirm roster history preservation and consent rules, save `TEST_REPORT.md` and `REVIEW.md` in `docs/handoffs/P4.4-INT/`, and update `docs/ROADMAP.md`.

---

### Phase 5 — Tournament & Event Management (`FR-0501`–`FR-0509`)

> **Pre-Gate Check:** Confirm `OD-07` (first-release tournament formats: league / knockout / group+knockout) and `OD-10` (fees/Razorpay model if `P5.2-BE` is included in pilot).

#### `P5.1-BE` — Events, Tournaments, Eligibility, Registrations, Fixtures & Publication
- **Track:** Backend (`backend/app/modules/tournaments/`)
- **PRD Scope:** `FR-0501`–`FR-0507`
- **Deliverables:** `Event`, `Tournament`, `EventCategory`, `Registration`, `RegistrationDocument`, `Venue`, `Fixture`, `ScheduleChange`; event types (`tournament`, `trial`, `camp`, `gathering`, `friendly` — `FR-0503`); registration eligibility validation (sport, category, age/roster bounds, registration window, capacity); organizer approve/reject/request-changes workflow (`FR-0505`); manual + configurable fixture/draw generation (`FR-0506`); publication controls (`FR-0507`).
- **Check:**
  - [ ] Ineligible teams or closed registration windows are rejected server-side.
  - [ ] Only authorized tournament organizers can approve registrations, generate/edit fixtures, or publish schedules.

##### Prompt 20 (`P5.1-BE`)
> Run the workflow for **P5.1-BE (Tournaments, Registrations & Fixtures)**:
> 1. Plan (`planner` -> `docs/handoffs/P5.1-BE/PLAN.md`) `FR-0501`–`FR-0507` in `backend/app/modules/tournaments/`: `Event`/`Tournament`/`EventCategory`/`Registration`/`Fixture`/`Venue`/`ScheduleChange`, eligibility validation, organizer review workflow, manual & configured fixture generation (`OD-07`), and publication state controls. Export OpenAPI schema.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P5.2-BE` — Registration Payments & Event Announcements *(P1)*
- **Track:** Backend (`backend/app/modules/tournaments/`, `payments/`)
- **PRD Scope:** `FR-0508`, `FR-0509`
- **Deliverables:** `PaymentTransaction`, `RefundRecord` with idempotent webhook/callback reconciliation (adapter pattern for Razorpay candidate — `PRD §12`) when fees are enabled; `Announcement` creation & audience-scoped delivery (`FR-0509`).
- **Check:**
  - [ ] Duplicate payment webhook callbacks are idempotent; invalid signatures rejected (`401`/`400`); fee logic bypasses cleanly when `fee_enabled=False`.

##### Prompt 21 (`P5.2-BE`)
> Run the workflow for **P5.2-BE (Tournament Payments & Announcements)**:
> 1. Plan (`planner` -> `docs/handoffs/P5.2-BE/PLAN.md`) `FR-0508`–`FR-0509`: fee configuration (`OD-10`), `PaymentTransaction`/`RefundRecord` with idempotent webhook verification adapter, and organizer announcements scoped to participants/audiences. Export OpenAPI schema.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P5.3-FE` — Unified Tournament Operations & Participant Event Flows
- **Track:** Frontend (`frontend/` — Expo Web + iOS + Android)
- **PRD Scope:** `FR-0501`–`FR-0509`, §6.1, §6.2
- **Deliverables:** Tournament Operations views (create/edit event, category & eligibility builder, registration review queue, fixture/schedule builder & official assignment, announcements composer); Participant & Public views (event discovery, eligible team/player registration flow, status tracking, published fixtures/schedules/standings).
- **Check:**
  - [ ] Organizer can configure categories, review registrations, and publish fixtures; ineligible participants see clear validation reasons.

##### Prompt 22 (`P5.3-FE`)
> Run the workflow for **P5.3-FE (Unified Tournament Operations & Event Discovery)**:
> 1. Plan (`planner` -> `docs/handoffs/P5.3-FE/PLAN.md`) `frontend/` screens for `FR-0501`–`FR-0509`: Tournament Operations workspace (event/category setup, registration review queue, fixture builder, official assignment, announcements) and Participant/Public event discovery, registration, status tracker, and schedule views.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P5.4-INT` — Phase 5 Exit & Acceptance Check (`AC-08`)
- **Check:**
  - [ ] `AC-08`: Organizer creates Rollball tournament, configures approved category/format, accepts registrations, publishes fixtures, and teams/fans view schedule on Expo Web + Mobile.

##### Prompt 23 (`P5.4-INT`)
> Run `tester` and `reviewer` for **P5.4-INT (Phase 5 Exit Check)**: verify `AC-08` end-to-end across `backend/` and `frontend/` (Web + Mobile), confirm eligibility and scope guards, save `TEST_REPORT.md` and `REVIEW.md` in `docs/handoffs/P5.4-INT/`, and update `docs/ROADMAP.md`.

---

### Phase 6 — Match Management, Live Scoring & MVP Hardening (`FR-0601`–`FR-0610`, `FR-0701`)

> **CRITICAL PRE-GATE (`PRD §9.3`, `OD-02`, `OD-08`, `OD-12`):** Do **NOT** implement `P6.1-BE` scoring logic until `docs/handoffs/P0.1-ARC/ROLLBALL_RULES_SPEC.md` is signed off (periods/duration, scoring actions, fouls/cards/substitutions, tie-breaks, finalization/reopen rules, and whether offline scoring is mandatory for pilot).

#### `P6.1-BE` — Match Engine, Rollball Rules Adapter, Event Ledger & P0 Baseline Stats
- **Track:** Backend (`backend/app/modules/matches/`, `sports_engine/rollball/`, `statistics/`)
- **PRD Scope:** `FR-0601`–`FR-0608`, `FR-0701`, §11.3
- **Deliverables:** `Match`, `MatchParticipant`, `MatchOfficialAssignment`, `MatchEvent` (append-only event ledger with `client_event_id` idempotency, `actor_id`, `server_timestamp`, `sequence_no`), `MatchState` (derived/rebuilt transactionally), `ScoreCorrection` (retains prior evidence + actor + reason), `Result`, `ResultApproval`, match state machine (`scheduled` -> `ready` -> `live` -> `paused` -> `completed` -> `submitted` -> `confirmed` / `cancelled`), Rollball rule adapter (`FR-0004`), and `PlayerMatchStat` / `TeamMatchStat` baseline derived from confirmed match events (`FR-0701`).
- **Check:**
  - [ ] Submitting the same `client_event_id` twice is idempotent (no duplicate score event).
  - [ ] Non-assigned scorer receives `403`; finalized/confirmed match rejects silent edits (`FR-0607`).
  - [ ] Score correction writes `ScoreCorrection` + recomputes `MatchState` from event ledger without erasing history.
  - [ ] Confirmed match generates `PlayerMatchStat` & `TeamMatchStat` traceable to `MatchEvent` IDs (`FR-0701`, PRD p.18 Important Data Rule).

##### Prompt 24 (`P6.1-BE`)
> Run the workflow for **P6.1-BE (Match Engine, Rollball Rules Adapter & P0 Baseline Stats)**:
> 1. Verify that `ROLLBALL_RULES_SPEC.md` (`OD-02`, `OD-08`) is approved first; flag any missing rule before coding.
> 2. Plan (`planner` -> `docs/handoffs/P6.1-BE/PLAN.md`) `FR-0601`–`FR-0608` and `FR-0701`: match setup & official assignment, Rollball rule adapter in `sports_engine/`, transactional idempotent `MatchEvent` ledger (`client_event_id`), `MatchState` rebuild, auditable `ScoreCorrection`, result submission/confirmation state machine, and baseline `PlayerMatchStat`/`TeamMatchStat` derivation. Export OpenAPI schema.
> 3. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P6.2-BE` — WebSocket Live Fan-Out, Reconnect Snapshot, Offline Sync & Timeline
- **Track:** Backend (`backend/app/modules/matches/`)
- **PRD Scope:** `FR-0604`, `FR-0609` *(P1)*, `FR-0610` *(P1)*, §11.3, §8 (Live scoring latency <2s)
- **Deliverables:** Authenticated/authorized WebSocket match channel (`ws/matches/{match_id}`) backed by Redis pub/sub; authoritative state snapshot on connect/reconnect (`last_sequence_no`); chronological live event timeline endpoint (`FR-0610`); batch offline-queued signed event sync endpoint with conflict policy (`FR-0609`, if enabled for pilot).
- **Check:**
  - [ ] Accepted score event publishes to connected WebSocket viewers within target latency (<2s under simulated pilot load).
  - [ ] Reconnecting client receives fresh authoritative snapshot + missed events in sequence order with zero duplicates or gaps.

##### Prompt 25 (`P6.2-BE`)
> Run the workflow for **P6.2-BE (WebSocket Live Scoring & Reconnect Sync)**:
> 1. Plan (`planner` -> `docs/handoffs/P6.2-BE/PLAN.md`) `FR-0604`, `FR-0609` (if `OD-12` requires offline sync for pilot), and `FR-0610`: WebSocket match channels with Redis pub/sub fan-out, sequence-numbered reconnect snapshots, chronological live event timeline, and WebSocket auth/visibility enforcement. Export OpenAPI/WS contract.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P6.3-FE` — Unified Scoring Console / Scorer Mode & Live Match Centre
- **Track:** Frontend (`frontend/` — Expo Web + iOS + Android)
- **PRD Scope:** `FR-0601`–`FR-0610`, `FR-0701`, §6.1, §6.2
- **Deliverables:** Shared scoring logic + WebSocket hook (`useMatchLiveChannel` with reconnect snapshot recovery & sequence deduplication); **Scorer Console / Mobile Scorer Mode** (assigned matches, clock/period controls, Rollball event buttons with unique `client_event_id`, correction modal requiring reason, submit/finalize flow, optional offline queue per `OD-12`); **Live Match Centre** (real-time scoreboard, chronological event timeline, match-derived box score).
- **Check:**
  - [ ] Double-taps/retries never create duplicate events (`client_event_id` idempotency).
  - [ ] Live Match Centre updates automatically without manual refresh and recovers cleanly after simulated WebSocket drop on both Web and Mobile.

##### Prompt 26 (`P6.3-FE`)
> Run the workflow for **P6.3-FE (Unified Scoring Console & Live Match Centre)**:
> 1. Plan (`planner` -> `docs/handoffs/P6.3-FE/PLAN.md`) `frontend/` screens and shared WebSocket client for `FR-0601`–`FR-0610` and `FR-0701`: assigned match list, Scorer Console / touch-optimized Mobile Scorer Mode (with unique `client_event_id` + optional offline queue if `OD-12` enabled), auditable correction modal, result submission/confirmation, and Live Match Centre with reconnect snapshot recovery & timeline.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P6.4-INT` — Release 1 MVP Pilot Hardening & Acceptance Gate (`AC-09`–`AC-14`)
- **Track:** Full-Stack + Ops (`backend/` + `frontend/`)
- **PRD Scope:** `AC-01`–`AC-14`, §8, §18 Sequence 6
- **Check:**
  - [ ] `AC-09`–`AC-12`: Scorer records Rollball events, viewers receive <2s updates, corrections & finalization are auditable, confirmed results feed baseline player/team stats.
  - [ ] `AC-13`: End-to-end Journeys A–E pass on Expo Web (supported browsers) and Android/iOS builds.
  - [ ] `AC-14`: Sentry/OpenTelemetry observability, Postgres backup/restore test, deployment rollback runbook, and security review pass with zero `Critical`/`High` issues.

##### Prompt 27 (`P6.4-INT`)
> Execute **P6.4-INT (Release 1 MVP Pilot Hardening & Acceptance Gate)**:
> 1. Plan (`planner` -> `docs/handoffs/P6.4-INT/PLAN.md`) pilot hardening tasks: observability (Sentry/OpenTelemetry), load & reconnect/idempotency tests for live scoring (`<2s` p95 target), backup/restore verification, and deployment/rollback runbook (`AC-13`, `AC-14`).
> 2. After approval, implement hardening (`developer`), run full end-to-end acceptance checks for `AC-01`–`AC-14` across `backend/` and `frontend/` (Web + Mobile) (`tester` -> `TEST_REPORT.md`), perform a full security/privacy/performance review (`reviewer` -> `REVIEW.md`), and update `docs/ROADMAP.md` & `docs/ARCHITECTURE.md` (`documenter`).

---

### Phase 7 — Statistics, Achievements & Rankings *(Release 2)* (`FR-0702`–`FR-0706`)

> **Pre-Gate Check:** Confirm `OD-09` (official vs unofficial Rollball player stats) and `FR-0704` (versioned ranking & tie-break formulas).

#### `P7.1-BE` — Career Aggregation, Ranking Engine, Achievement Verification & Certificates
- **Track:** Backend (`backend/app/modules/statistics/`, `professionals/`)
- **PRD Scope:** `FR-0702`–`FR-0706`, PRD p.18 Important Data Rule
- **Deliverables:** `CareerAggregate`, `LeaderboardSnapshot`, `RankingRuleVersion`; Celery/background recomputation on confirmed match results; versioned reproducible leaderboard endpoints; authorized achievement verification (`approve`/`reject`/`request_evidence`); downloadable PDF/signed certificate generator (`FR-0705`).
- **Check:**
  - [ ] Self-reported achievements NEVER alter `CareerAggregate` or `LeaderboardSnapshot` official stats.
  - [ ] Re-running `RankingRuleVersion` against confirmed matches produces deterministic identical rankings.

##### Prompt 28 (`P7.1-BE`)
> Run the workflow for **P7.1-BE (Career Stats, Rankings & Certificates — Release 2)**:
> 1. Plan (`planner` -> `docs/handoffs/P7.1-BE/PLAN.md`) `FR-0702`–`FR-0706`: career/tournament stat aggregation from confirmed matches (`CareerAggregate`), versioned ranking & tie-break engine (`RankingRuleVersion`, `LeaderboardSnapshot`), achievement verification workflow, and downloadable certificates. Enforce strict separation of verified match stats from self-reported claims. Export OpenAPI schema.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P7.2-FE` — Unified Leaderboards, Career Stats & Certificates
- **Track:** Frontend (`frontend/` — Expo Web + iOS + Android)
- **Deliverables:** Filterable leaderboards (with rule-version metadata), player/team career stats views, achievement verification queue for reviewers, certificate preview & cross-platform download/share.
- **Check:**
  - [ ] Verified match stats vs self-reported achievements remain visually distinct; `tsc`, `lint`, Jest, and Web export pass.

##### Prompt 29 (`P7.2-FE`)
> Run the workflow for **P7.2-FE (Unified Leaderboards, Career Stats & Certificates)**:
> 1. Plan (`planner` -> `docs/handoffs/P7.2-FE/PLAN.md`) `frontend/` screens for `FR-0702`–`FR-0706`: leaderboards with rule-version metadata, career stats breakdown, achievement reviewer queue, and cross-platform certificate download/share.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P7.3-INT` — Phase 7 Exit Check
- **Check:**
  - [ ] Ranking calculations match documented `RankingRuleVersion` test fixtures; zero self-reported data leaks into official stats (`PRD §10` Important Data Rule).

##### Prompt 30 (`P7.3-INT`)
> Run `tester` and `reviewer` for **P7.3-INT (Phase 7 Exit Check)**: validate `FR-0702`–`FR-0706` formula reproducibility, certificate access control, and strict isolation of self-reported vs match-derived stats across `backend/` and `frontend/` (Web + Mobile). Save reports in `docs/handoffs/P7.3-INT/` and update `docs/ROADMAP.md`.

---

### Phase 8 — Public Platform, Discovery & Sports Networking *(Release 2)* (`FR-0801`–`FR-0806`)

> **Pre-Gate Check:** Confirm `OD-13` (ratings vs written reviews vs endorsements & dispute moderation rules).

#### `P8.1-BE` — Public Search, Visibility-Filtered Public APIs, Follow, Reviews & Notifications
- **Track:** Backend (`backend/app/modules/discovery/`, `notifications/`)
- **PRD Scope:** `FR-0801`–`FR-0806` *(excluding `FR-0805` P2 messaging unless scheduled)*
- **Deliverables:** Indexed public search across players, coaches, physios, clubs, teams, events (`FR-0801`); public profile/team/org endpoints strictly respecting visibility & minor rules (`FR-0802`); `Follow` & `ConnectionRequest` (`FR-0803`); moderated `Review` & `ReviewReport` dispute controls (`FR-0804`); `Notification` + Celery/FCM/APNs push delivery & preferences (`FR-0806`).
- **Check:**
  - [ ] Unauthenticated search/public endpoints never return private contacts, DOBs, documents, or minor private profiles.
  - [ ] Reported reviews enter moderation hold per policy; notification preferences/opt-outs respected.

##### Prompt 31 (`P8.1-BE`)
> Run the workflow for **P8.1-BE (Search, Discovery, Reviews & Push Notifications — Release 2)**:
> 1. Plan (`planner` -> `docs/handoffs/P8.1-BE/PLAN.md`) `FR-0801`–`FR-0804` and `FR-0806` (`FR-0805` deferred unless confirmed): filtered public search, visibility-safe public endpoints, follow/connection requests, moderated reviews/endorsements & reporting (`OD-13`), and in-app + FCM/APNs notification pipeline. Export OpenAPI schema.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P8.2-FE` — Unified Discovery, Public Views, Reviews & Notifications
- **Track:** Frontend (`frontend/` — Expo Web + iOS + Android)
- **Deliverables:** Public sport landing & search/filter directory, shareable public athlete/team/org/tournament views (`(public)/`), follow/connect actions, submit/report reviews, review dispute moderation queue (responsive table on Web), notification inbox + FCM/APNs registration (native) + notification preferences.
- **Check:**
  - [ ] Deep links & public web URLs work unauthenticated without leaking hidden fields; push registration degrades cleanly on Web.

##### Prompt 32 (`P8.2-FE`)
> Run the workflow for **P8.2-FE (Unified Discovery, Public Views, Reviews & Notifications)**:
> 1. Plan (`planner` -> `docs/handoffs/P8.2-FE/PLAN.md`) `frontend/` screens for `FR-0801`–`FR-0806`: public landing & search directory, shareable public profile/team/org/tournament routes, follow/connect, review submission & moderation console, FCM/APNs registration on native, and notification inbox/preferences.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P8.3-INT` — Phase 8 Exit Check
- **Check:**
  - [ ] Privacy & moderation audit confirms zero PII leaks on public routes and working dispute/reporting workflows across Expo Web + Mobile.

##### Prompt 33 (`P8.3-INT`)
> Run `tester` and `reviewer` for **P8.3-INT (Phase 8 Exit Check)**: audit public search/profile visibility, minor protections, review moderation, and push/in-app notifications across `backend/` and `frontend/` (Web + Mobile). Save reports in `docs/handoffs/P8.3-INT/` and update `docs/ROADMAP.md`.

---

### Phase 9 — AI Assistance & Multi-Sport Expansion *(Release 3)* (`FR-0901`–`FR-0905`)

#### `P9.1-BE` — Multi-Sport Validation Adapter & Privacy-Safe AI Insights
- **Track:** Backend (`backend/app/modules/sports_engine/`, `ai/`)
- **PRD Scope:** `FR-0901`–`FR-0905`
- **Deliverables:** Second-sport configuration + rule adapter + test suite proving zero changes to core identity/org/tournament/match infrastructure (`FR-0904`, `FR-0905`, Phase 9 exit criterion); AI summary & informational training guidance service grounded strictly in caller-permitted sports data with PII redaction, opt-out respect, and explicit non-medical/non-selection disclaimers (`FR-0901`–`FR-0903`, `PRD §2.3` non-goals).
- **Check:**
  - [ ] Second sport passes end-to-end registration -> tournament -> match scoring -> stats validation using existing shared services.
  - [ ] AI service never leaks cross-user private data, never makes automated eligibility/selection decisions (`PRD §2.3`), and degrades gracefully on provider timeout.

##### Prompt 34 (`P9.1-BE`)
> Run the workflow for **P9.1-BE (Multi-Sport Validation & AI Insights — Release 3)**:
> 1. Plan (`planner` -> `docs/handoffs/P9.1-BE/PLAN.md`) `FR-0901`–`FR-0905`: onboard and validate a second sport module behind `sports_engine/` without refactoring core platform services, and build privacy-safe AI athlete/match summaries & informational training guidance (with consent/opt-out, PII redaction, timeout fallback, and non-medical/non-selection guardrails). Export OpenAPI schema.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P9.2-FE` — Unified Multi-Sport Switcher, Admin Sport Console & AI Insights
- **Track:** Frontend (`frontend/` — Expo Web + iOS + Android)
- **Deliverables:** Platform Admin sport metadata/rules/activation validation UI, multi-sport selector across workspaces/profiles, AI performance summary & informational training guidance cards with opt-out controls and non-medical disclaimers.
- **Check:**
  - [ ] Unvalidated sport cannot be activated in Admin UI; second sport workflows render cleanly without hardcoded Rollball labels; opt-out disables AI cards immediately.

##### Prompt 35 (`P9.2-FE`)
> Run the workflow for **P9.2-FE (Unified Multi-Sport & AI Guidance)**:
> 1. Plan (`planner` -> `docs/handoffs/P9.2-FE/PLAN.md`) `frontend/` screens for `FR-0901`–`FR-0905`: Platform Admin sport configuration/activation console, multi-sport workspace/profile switcher, and AI summary/training guidance cards with opt-out controls and non-medical disclaimers.
> 2. Pause for my approval, then execute `developer` -> `tester` -> `reviewer` -> `documenter`.

---

#### `P9.3-INT` — Phase 9 Exit Check
- **Check:**
  - [ ] Second sport passes configuration/rules/match/stats validation end-to-end (`PRD §17.1` Phase 9 Exit).
  - [ ] AI features pass privacy, consent, graceful degradation, and non-medical/non-selection safety review.

##### Prompt 36 (`P9.3-INT`)
> Run `tester` and `reviewer` for **P9.3-INT (Phase 9 Exit Check)**: validate the second-sport end-to-end dry run and AI privacy/safety audit across `backend/` and `frontend/` (Web + Mobile). Save reports in `docs/handoffs/P9.3-INT/` and update `docs/ROADMAP.md`.
