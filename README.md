# Athletic_360

Rollball-first, multi-sport-ready sports management and athlete discovery platform built with a **FastAPI + PostgreSQL + Redis** modular monolith (`backend/`) and a **unified Expo (iOS, Android, and Expo Web)** application (`frontend/`).

## Repository Layout

- `backend/` — FastAPI + PostgreSQL + Redis + WebSockets modular monolith (`uv`, SQLAlchemy 2.x, Alembic, Pydantic v2)
- `frontend/` — Unified React Native + Expo + Expo Router + Expo Web app (TypeScript, TanStack Query, Zustand, `src/theme/` StyleSheet tokens, SecureStore)
- `docker-compose.yml` — Local development stack (`postgres`, `redis`, `backend`, plus optional `--profile web` Expo Web container)
- `docs/` — Project & workflow documentation:
  - [Product Context](docs/PRODUCT.md)
  - [Architecture](docs/ARCHITECTURE.md)
  - [Roadmap & Progress](docs/ROADMAP.md)
  - [AI Development Workflow & Agent Switching](docs/WORKFLOW.md)
  - [Phased Build Playbook & Prompts](docs/BUILD_PLAYBOOK.md)
- `AGENTS.md` — Shared, tool-agnostic AI agent instructions and coding principles
- `GEMINI.md` — Antigravity/Gemini-specific adapter
- `.agents/` — Antigravity custom agents (`.agents/agents/*.md`) and reusable skills (`.agents/skills/*/SKILL.md`)

## Local Development Quickstart

1. Copy `.env.example` to `.env` and adjust any local settings if needed.
2. Start database, Redis, and backend API via Docker Compose:
   ```bash
   docker compose up -d
   ```
3. Run the Expo frontend locally (Web, iOS Simulator, or Android Emulator):
   ```bash
   cd frontend && npm install && npm start
   ```
   Or run Expo Web inside Docker:
   ```bash
   docker compose --profile web up -d
   ```
