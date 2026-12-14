# Implementation Plan: Super Admin as Single International Federation + International Tournaments

## 1. Goal
Align the organization approval hierarchy so **Super Admin** acts as the **single International Federation** and can **create International-level tournaments**, while keeping the Day-1 fallback active when lower-tier organizations (`national`, `state`, `district`/`club`) do not exist yet.

## 2. Confirmed Requirements & Scope
1. **Updated Organization Hierarchy**
   - **Super Admin** = single **International Federation** (cannot be registered publicly via `/profile`).
   - **National Federation** (`national`, multiple allowed) -> `parent_org_id = NULL`, **approved directly by Super Admin**.
   - **State Federation** (`state`, multiple allowed) -> approved by a verified **National Federation** (or **Day-1 fallback to Super Admin** when no verified National Federation exists yet).
   - **District / Club** (`district`, `club`, multiple allowed) -> approved by a verified **State Federation** in the same State (or **Day-1 fallback to Super Admin** when no verified State Federation exists in that State yet).
   - **Player / Coach** -> approved by a verified **Club / District / State** in the same State (or **Day-1 fallback to Super Admin** when none exists in that State yet).
   - **Super Admin Approval Queue**: surfaces `national` federations and Day-1 fallback pending items (`parent_org_id IS NULL` / `approver_org_id IS NULL`) so Super Admin is not cluttered by items that already have a National/State/Club approver.

2. **International Tournament Creation (v1)**
   - **Super Admin only** can create **International** tournaments (`level = "international"`):
     - `title`, `sport_id` (defaults to active `rollball`), `level` (`international`), `host_country` / `venue`, `start_date`, `end_date`, `registration_deadline`, `description` (optional), `status` (`draft` | `published` | `closed`).
   - Authenticated users can list International tournaments (`GET /api/v1/tournaments`).
   - Super Admin can update tournament status (`PATCH /api/v1/tournaments/{tournament_id}/status`).
   - **Out of scope (per `docs/PRODUCT.md` `OD-02`/`OD-08`)**: match scoring rules, tie-breakers, fixtures, and team entry brackets.

## 3. Security, Privacy & Reliability Boundaries
- All tournament Pydantic schemas use `StrictSchema` (`extra="forbid"`).
- `POST /api/v1/tournaments` and `PATCH /api/v1/tournaments/{id}/status` enforce active `super_admin` role check (`403` otherwise) and write `audit_logs` entries.
- Date validation enforces `end_date >= start_date` and optional `registration_deadline <= start_date`.
- `alembic` migration updates `organization_types` cleanly without wiping existing user/super-admin rows.

## 4. Ordered Implementation Tasks & Files

### Phase A — Database Migration & Hierarchy Rules (`backend/`)
1. **Alembic migration `backend/alembic/versions/0003_intl_hierarchy_and_tournaments.py`**
   - Update `organization_types`: set `national.approver_type_code = NULL` (approved by Super Admin) and `national.display_order = 1` (or keep `international` inactive/hidden from signup while preserving FK integrity).
   - Create `tournaments` table (`id`, `sport_id`, `created_by_user_id`, `title`, `level`, `host_location`, `start_date`, `end_date`, `registration_deadline`, `description`, `status`, timestamps/soft-delete columns).
2. **Seed & Organization Rules**
   - Update `backend/app/core/seed_data.py` (`ORGANIZATION_TYPES`: `national` has `approver_type_code = None`).
   - Update `backend/app/modules/organizations/service.py` and `router.py`:
     - Exclude `international` from `list_organization_types` for public registration and reject `international` org creation with `400`/`422`.
     - Route `national` directly to Super Admin (`parent_org_id = None`); keep Day-1 fallback (`parent_org_id = None`) for `state`/`district`/`club` when no verified parent exists in the expected tier.
     - Update `list_pending_for_reviewer` / queue filtering so Super Admin queue shows `national` orgs + Day-1 fallback items (`parent_org_id IS NULL` / `approver_org_id IS NULL`).

### Phase B — Tournaments Backend Module (`backend/app/modules/tournaments/`)
3. **Create module files**:
   - `backend/app/modules/tournaments/__init__.py`
   - `backend/app/modules/tournaments/models.py` (`Tournament` SQLAlchemy model)
   - `backend/app/modules/tournaments/schemas.py` (`CreateTournamentRequest`, `UpdateTournamentStatusRequest`, `TournamentSummary`)
   - `backend/app/modules/tournaments/service.py` (create, list, update status + audit logging + RBAC enforcement)
   - `backend/app/modules/tournaments/router.py` (`POST /tournaments`, `GET /tournaments`, `PATCH /tournaments/{tournament_id}/status`)
   - Register router in `backend/app/api/v1/router.py` and import `Tournament` in `backend/alembic/env.py`.

### Phase C — Frontend UI Updates (`frontend/`)
4. **API & Types**:
   - Update `frontend/src/lib/types.ts` (`TournamentSummary`, `CreateTournamentRequest`, `TournamentStatus`).
   - Update `frontend/src/lib/api.ts` (`tournamentsApi`: `list`, `create`, `updateStatus`).
5. **Hierarchy & Super Admin Tournament UI**:
   - Update `frontend/src/app/(protected)/profile.tsx`: remove `International Federation` from signup dropdown; show `"Super Admin (International Federation)"` when `National` (or Day-1 fallback) routes to Super Admin.
   - Add `frontend/src/app/(protected)/tournaments.tsx`: Super Admin International Tournament creation form + tournament list with `Publish` / `Close` status actions (read-only view for non-super-admin users).
   - Update `frontend/src/app/(protected)/dashboard.tsx` and/or `approvals.tsx` with direct navigation to International Tournaments for `super_admin`.

### Phase D — Verification & Docs
6. **Tests & Checks**:
   - Update `backend/tests/test_auth_profiles_hierarchy.py` for the new hierarchy (`Super Admin` -> `National` -> `State` -> `District/Club` + Day-1 fallback + `international` signup rejection) and add International Tournament RBAC/validation/CRUD tests.
   - Update `frontend/__tests__/auth_profile_flow.test.tsx` for updated org type options and tournament flow.
   - Run `pytest -v`, `ruff check .`, `alembic upgrade head`, `npm test`, `tsc --noEmit`, `eslint .`, and `npx expo export --platform web`.
