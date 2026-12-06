# Roadmap & Progress — Athletic_360

## Current Phase
- **Phase 0 (`P0.0-WF`, `P0.2-BE`, `P0.3-FE`):** *Foundation Complete* — Workflow/docs aligned, `docker-compose.yml` configured, `backend/` FastAPI + Postgres + Redis + Alembic + `sports_engine` scaffolded, `frontend/` unified Expo Web + Mobile + `src/theme/` scaffolded.
- **Next Milestone:** Complete `P0.1-ARC` (RBAC matrix, ER diagram, API conventions, Rollball spec template) and proceed to Phase 1 (`P1.1-BE` Auth & Sessions).

## Feature Backlog (Mapped to `docs/BUILD_PLAYBOOK.md`)

| Phase | Domain | Status | Notes |
| :--- | :--- | :--- | :--- |
| **Phase 0** | Product & Technical Foundation (`FR-0001`–`FR-0005`) | In Progress | `docker-compose.yml`, `backend/` core + `sports_engine`, `frontend/` Expo Web+Mobile + `src/theme/` |
| **Phase 1** | Authentication, Multi-Role & RBAC (`FR-0101`–`FR-0108`) | Not started | Release 1 MVP (`AC-01`–`AC-02`) |
| **Phase 2** | Organization & Federation Governance (`FR-0201`–`FR-0208`) | Not started | Release 1 MVP (`AC-03`–`AC-04`) |
| **Phase 3** | Athlete, Coach & Physio Profiles (`FR-0301`–`FR-0309`) | Not started | Release 1 MVP (`AC-05`–`AC-06`) |
| **Phase 4** | Team & Club Management (`FR-0401`–`FR-0407`) | Not started | Release 1 MVP (`AC-07`) |
| **Phase 5** | Tournament & Event Management (`FR-0501`–`FR-0509`) | Not started | Release 1 MVP (`AC-08`) |
| **Phase 6** | Match Engine, Live Scoring & Hardening (`FR-0601`–`FR-0610`, `FR-0701`) | Not started | Release 1 MVP (`AC-09`–`AC-14`) — *Gated on `OD-02`/`OD-08` Rollball spec* |
| **Phase 7** | Statistics, Achievements & Rankings (`FR-0702`–`FR-0706`) | Not started | Release 2 |
| **Phase 8** | Public Platform, Discovery & Networking (`FR-0801`–`FR-0806`) | Not started | Release 2 |
| **Phase 9** | AI Assistance & Multi-Sport Expansion (`FR-0901`–`FR-0905`) | Not started | Release 3 |

## Status Legend
- `Not started` -> `Planning` -> `Awaiting Approval` -> `In Progress` -> `Testing` -> `In Review` -> `Done`

## Completed Milestones Log
- **2026-12-07:** Initialized Athletic_360 workflow & playbook (`docs/BUILD_PLAYBOOK.md`), `docker-compose.yml`, `backend/` core + `sports_engine` + Alembic seed (`9/9` pytest, `ruff` clean), and `frontend/` unified Expo Web + Mobile + `src/theme/` (`4/4` jest, `tsc`, `expo lint`, `expo export --platform web` clean).
