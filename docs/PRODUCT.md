# Product Context — Athletic_360

> **Status:** Working PRD v0.1 baseline captured; Release 1 targets an operational **Rollball-first** MVP with a multi-sport-ready modular architecture.

## Vision
Create a trusted digital sports ecosystem where organizations can govern and run competitions, athletes and professionals can build verifiable career records, and the wider sports community can discover and connect with talent.

## Three Product Pillars
1. **Athlete Management:** Player, coach, and physio profiles, career affiliations, verifiable achievements, and match-derived statistics.
2. **Tournament Management:** Organization governance, team rosters, event/tournament registration, fixtures, live match scoring, and result publication.
3. **Athlete Engagement & AI:** Community discovery, follows/connections, moderated reviews, notifications, and later privacy-safe AI insights.

## Release Scope Boundaries
- **Release 1 (Operational Rollball MVP):** Phases 0–6 + `FR-0701` (match-derived baseline stats) + Acceptance Criteria `AC-01`–`AC-14`.
- **Release 2 (Athlete Ecosystem):** Phases 7–8 (`FR-0702`–`FR-0806`: career aggregates, versioned rankings, certificates, discovery, reviews, notifications).
- **Release 3 (Intelligent Multi-Sport Platform):** Phase 9 (`FR-0901`–`FR-0905`: second-sport validation and privacy-safe AI summaries/training guidance).

## Core Personas & RBAC Roles
`Platform Admin`, `Federation Admin`, `Association Admin`, `Club / Academy Admin`, `Tournament Organizer`, `Scorer / Match Official`, `Player`, `Coach / Physio`, `General User`.
- One person holds **one account** and may hold **multiple role assignments** across scoped organizations/tournaments/matches (`FR-0104`–`FR-0105`).
- Backend enforces RBAC + resource/organization scope on every protected endpoint and WebSocket channel (`FR-0106`).

## Privacy, Security & Safety Boundaries
- **Least privilege & ownership/scope isolation**: Derive caller identity strictly from the authenticated user and enforce explicit role + org/team/tournament/match scope checks.
- **Minimal exposure & minor safeguarding**: Apply field-level profile visibility (sensitive contact/document fields private by default) and enforce age/guardian consent safeguards before onboarding under-18 athletes (`PRD §13.2`).
- **Verified vs self-reported truth**: Distinguish `self_reported`, `pending`, `verified`, `rejected`, and `expired` records; never mix manually claimed achievements into official match-derived statistics (`PRD §10` Important Data Rule).
- **Auditable competition data**: Match events are append-only/idempotent; score corrections retain prior evidence with actor, timestamp, and reason; finalized results resist silent edits.
- **Non-goals for Release 1**: Unrestricted social network messaging/feeds, automated AI player selection/eligibility decisions, computer-vision video tracking, or non-Rollball sports active at launch.

## Open Decisions Tracker (`OD-01`–`OD-15`)

| ID | Decision Needed | Phase Gate | Status |
| :--- | :--- | :--- | :--- |
| `OD-01` | First pilot Rollball federation/association & official record approvers | Phase 1/2 | Open |
| `OD-02` | Authoritative Rollball rulebook/version (scoring, periods, subs, tie-breaks) | **Phase 6 Hard Gate** | Open |
| `OD-03` | Exact pilot organization levels & legal entities | Phase 2 | Open |
| `OD-04` | Mandatory registration fields & verification documents | Phase 2/3 | Open |
| `OD-05` | Age groups & under-18 guardian consent requirements | Phase 3/4 | Open |
| `OD-06` | Concurrent multi-club registration & transfer/NOC rules | Phase 4 | Open |
| `OD-07` | Supported first-release tournament formats (league/knockout/group+KO) | Phase 5 | Open |
| `OD-08` | Match scoring, approval, finalization & reopen policy | **Phase 6 Hard Gate** | Open |
| `OD-09` | Official vs unofficial Rollball player statistics | Phase 6/7 | Open |
| `OD-10` | Fee collection entity, Razorpay integration & refund/dispute rules | Phase 5 P1 | Open |
| `OD-11` | Initial launch languages & localization scope | Release 1 | Open |
| `OD-12` | Scorer devices, venue connectivity & whether offline scoring is mandatory for pilot | Phase 6 | Open |
| `OD-13` | Public review format (ratings vs text vs endorsements) & dispute moderation | Phase 8 | Open |
| `OD-14` | Exact web vs mobile feature priorities for first pilot | Release 1 | Resolved (Unified Expo Web + Mobile) |
| `OD-15` | Target pilot size (orgs, players, teams, tournaments, concurrent viewers) | Phase 6 Hardening | Open |
