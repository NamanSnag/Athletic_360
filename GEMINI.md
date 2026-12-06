# GEMINI.md — Antigravity & Gemini Adapter

This file configures Antigravity-specific discovery and execution behavior for this project.
All shared project context, coding principles, security/privacy rules, and lifecycle gates live in [AGENTS.md](AGENTS.md) — follow `AGENTS.md` without duplicating it here.

## Antigravity Customization Layout

- **Custom Agents**: `.agents/agents/*.md` (`planner`, `developer`, `tester`, `reviewer`, `documenter`). All support `mainAgent: true` (selectable directly via `/agents` or agent picker) and `subagent: true` (invocable via `invoke_subagent`) with `model: inherit`.
- **Reusable Skills**: `.agents/skills/<skill-name>/SKILL.md` (loaded progressively on demand or via `/<skill-name>`):
  - `karpathy-coding-principles`
  - `feature-planning`
  - `architecture-analysis`
  - `feature-implementation`
  - `code-review`
  - `testing-debugging`
  - `documentation-maintenance`
  - `security-performance-review`

## Antigravity Execution Conventions

- **Read before acting**: Check `AGENTS.md`, `docs/PRODUCT.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, and any active `docs/handoffs/` artifacts before proposing or editing code.
- **Subagent delegation**: When invoking a custom subagent with `invoke_subagent`, pass exact file paths (`AGENTS.md`, relevant `docs/handoffs/` files, and target source paths) in the prompt because subagents start with a fresh context window.
- **Approval & sandbox discipline**: Respect human approval gates at Planning (Step 3) and Final Completion (Step 9), as well as Antigravity command/sandbox prompts. Never run `git commit`, `git push`, deployments, or destructive shell commands without explicit user confirmation.
- **Accuracy**: Only report file paths, symbols, behaviors, and test outputs directly observed in this session.
