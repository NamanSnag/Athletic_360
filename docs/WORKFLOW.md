# AI Development Workflow & Agent Switching Guide

Designed for a **solo developer** using Antigravity (IDE, Desktop App, or `agy` CLI) and portable to other coding agents via `AGENTS.md`.

---

## 1. The 9-Step Development Lifecycle

| Step | Owner | Deliverable / Gate |
| :--- | :--- | :--- |
| 1. Requirement analysis | `planner` | Clarified scope, assumptions, and constraints |
| 2. Planning | `planner` | `docs/handoffs/<feature>/PLAN.md` |
| **3. Human approval** | **You** | Explicit approval before any implementation |
| 4. Implementation | `developer` | Minimal, surgical code changes + sanity checks |
| 5. Automated testing | `tester` | Unit/integration tests + `docs/handoffs/<feature>/TEST_REPORT.md` |
| 6. Code review | `reviewer` | Severity-ranked findings in `docs/handoffs/<feature>/REVIEW.md` |
| 7. Fixes | `developer` + `tester`/`reviewer` | Resolved issues + re-verified tests/review |
| 8. Documentation update | `documenter` | Updated `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, feature docs |
| **9. Human approval** | **You** | Final sign-off (and optional manual approval for `git commit`) |

### Non-Negotiable Rules
- No automatic deployment, destructive commands, or Git commits without your approval.
- No agent may assume a prior step passed without reading the code/tests/report and verifying it.
- **Sub-Phase Checkpoints (`P<phase>.<subphase>-BE/FE/INT`):** Work progresses per sub-phase in [docs/BUILD_PLAYBOOK.md](BUILD_PLAYBOOK.md). Do not advance until the current sub-phase's automated checks pass.
- **OpenAPI Contract Sync Gate:** Every `BE` sub-phase that adds or changes API schemas must regenerate/export OpenAPI before the paired `FE` sub-phase consumes it.
- **Stakeholder Pre-Gates:** Do not hardcode unapproved Rollball rules (`OD-02`, `OD-08`) or unresolved pilot decisions (`docs/PRODUCT.md`) ahead of their gated phase.

---

## 2. Lightweight Handoff Protocol (`docs/handoffs/`)

For any non-trivial feature or bug fix, keep a folder `docs/handoffs/<feature-slug>/`:
- `PLAN.md` (written by `planner`): goal, assumptions, impacted files, ordered tasks, test plan, risks/safety checks.
- `TEST_REPORT.md` (written by `tester`): tests added, commands run, pass/fail output, uncovered edge cases.
- `REVIEW.md` (written by `reviewer`): findings grouped by `Critical` / `High` / `Medium` / `Low`, security/privacy check, verdict.
- `README.md` (written by `documenter`): verified summary once approved.

For tiny single-file fixes, an inline response summary in chat is fine—no heavy paperwork required.

---

## 3. How to Select and Switch Agents in Antigravity

All 5 custom agents live in `.agents/agents/` with `mainAgent: true`, `subagent: true`, and `model: inherit`:

- **Antigravity CLI (`agy`)**:
  - Run `/agents` to open the Agent Manager panel and select `planner`, `developer`, `tester`, `reviewer`, or `documenter` as your active agent, or switch mid-workflow.
  - Or stay in the main agent and ask it to delegate: *"Use the `planner` subagent to..."* (invokes `invoke_subagent`).
- **Antigravity IDE / Desktop App**:
  - Select the custom agent from the agent/subagent selector (or ask the main conversation to invoke `@planner`, `@developer`, `@tester`, `@reviewer`, or `@documenter`), and invoke any skill explicitly with `/<skill-name>` (e.g., `/karpathy-coding-principles`, `/feature-planning`).
- **Model switching & other coding tools**:
  - Because `model: inherit` is set on all custom agents, changing your active model in Antigravity switches all agents automatically without editing any config files.
  - To use another coding agent (Claude Code, Codex, Cursor), point it to `AGENTS.md`, `docs/`, and `.agents/skills/*/SKILL.md`—no rewrite needed.

---

## 4. Example Prompts for Each Agent

- **Planner (`planner`)**
  > "Plan our backend foundation based on `docs/PRODUCT.md` and `docs/ARCHITECTURE.md`. Clarify any missing requirements first, and write a plan to `docs/handoffs/backend-foundation/PLAN.md`. Do not write application code."

- **Developer (`developer`)**
  > "Implement the approved plan in `docs/handoffs/<feature-slug>/PLAN.md`. Follow `karpathy-coding-principles`, touch only what the plan specifies, and run relevant checks."

- **Tester (`tester`)**
  > "Write unit and integration tests for `docs/handoffs/<feature-slug>/PLAN.md`, test boundary and invalid-input cases, run the suite, and save results to `docs/handoffs/<feature-slug>/TEST_REPORT.md`."

- **Reviewer (`reviewer`)**
  > "Review the changes against `AGENTS.md`, `docs/PRODUCT.md`, and `docs/handoffs/<feature-slug>/PLAN.md`. Check code quality, security/privacy, performance, and test coverage, and write severity-ranked findings to `docs/handoffs/<feature-slug>/REVIEW.md` without modifying code."

- **Documenter (`documenter`)**
  > "Update `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, and feature documentation to reflect the verified implementation and `TEST_REPORT.md`/`REVIEW.md`."
