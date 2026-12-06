# Shared Project Instructions

> **Source of truth** for all AI coding agents (Antigravity, Claude Code, Codex, Cursor, etc.). Tool-specific behavior lives in tool adapters (such as `GEMINI.md`).

## 1. Project Overview

**Athletic_360** is a Rollball-first, multi-sport-ready sports management and athlete discovery ecosystem using a **FastAPI + PostgreSQL + Redis + WebSockets** modular monolith backend (`backend/`) and a **unified React Native + Expo + Expo Router + Expo Web + TanStack Query + Zustand + TypeScript** frontend (`frontend/` targeting iOS, Android, and Web).

- **Product scope & domain rules**: [docs/PRODUCT.md](docs/PRODUCT.md)
- **System architecture & stack**: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- **Milestones & progress**: [docs/ROADMAP.md](docs/ROADMAP.md)
- **Multi-agent workflow & handoffs**: [docs/WORKFLOW.md](docs/WORKFLOW.md)
- **Phased build playbook & prompts**: [docs/BUILD_PLAYBOOK.md](docs/BUILD_PLAYBOOK.md)

*Rule:* Never invent files, frameworks, endpoints, or commands that do not exist in the repository. Verify current files before proposing changes.

## 2. Core Coding Principles (Karpathy-Inspired)

1. **Think before coding**: Do not assume or hide confusion. Surface ambiguities, missing requirements, and tradeoffs before writing code.
2. **Simplicity first**: Write the minimum code that solves the requested problem. Avoid speculative features, premature abstractions, single-use wrappers, and unrequested configurability.
3. **Surgical changes**: Touch only what the task requires. Match existing style, leave unrelated code untouched, and remove only unused imports/variables/code created by your own edits.
4. **Goal-driven execution**: Convert tasks into verifiable success criteria (reproducing tests, assertions, type/lint checks) and verify them before claiming completion.

## 3. Security, Privacy & Reliability Standards

- **Sensitive data & PII protection**: Treat user accounts, credentials, personal data, minor/under-18 athlete records, and private domain records as sensitive. Enforce authentication, per-user/org/match ownership & scope checks, strict server-side input validation (`extra="forbid"`), field-level visibility defaults, and avoid logging raw sensitive payloads or secrets.
- **Mobile & Expo Web auth boundary**: Keep access tokens in memory on all platforms; store refresh tokens in hardware-backed `expo-secure-store` on iOS/Android and `HttpOnly; Secure; SameSite=Lax` cookies on Expo Web (never `AsyncStorage` or `localStorage`); enforce HTTPS in non-dev builds.
- **Domain truth & rule gates**: Never hardcode unapproved Rollball match scoring rules (`docs/PRODUCT.md` `OD-02`/`OD-08`), and never mix self-reported achievements into official match-derived statistics.
- **Fail safely**: Handle network, database, WebSocket, and external API/AI errors gracefully without fabricating data or exposing internal stack traces.

## 4. Development Lifecycle & Approval Gates

All feature work follows this 9-step lifecycle:

1. **Requirement analysis** (`planner`)
2. **Planning** (`planner`) -> writes/updates plan in `docs/handoffs/`
3. **Human approval** *(required before any implementation)*
4. **Implementation** (`developer`)
5. **Automated testing** (`tester`) -> writes/runs tests and records report
6. **Code review** (`reviewer`) -> produces severity-ranked findings
7. **Fixes** (`developer` + re-verification by `tester`/`reviewer`)
8. **Documentation update** (`documenter`)
9. **Human approval for final completion** *(required before closing)*

### Hard Guardrails
- **No autonomous commits, pushes, deployments, or destructive operations** (`rm -rf`, DB drops, force resets) without explicit user approval.
- **No unverified handoffs**: Never assume another agent's output is complete or passing—verify files, diffs, and test outputs directly.
- **Scope discipline**: Only implement approved requirements.

## 5. Agent Roles & Context Continuity

| Role | Agent File | Primary Responsibility |
| :--- | :--- | :--- |
| Planner | `.agents/agents/planner.md` | Analyze requirements & architecture; produce plan; never implement |
| Developer | `.agents/agents/developer.md` | Implement approved plan surgically; run relevant tests |
| Tester | `.agents/agents/tester.md` | Write unit/integration tests; test edge cases; verify fixes |
| Reviewer | `.agents/agents/reviewer.md` | Audit quality, security, privacy, performance, and coverage |
| Documenter | `.agents/agents/documenter.md` | Update `docs/` and progress only for verified work |

When switching agents or models, hand off state through documented files in `docs/handoffs/` (plan, test report, review findings) and keep `docs/ROADMAP.md` current so context is never trapped in chat history.
