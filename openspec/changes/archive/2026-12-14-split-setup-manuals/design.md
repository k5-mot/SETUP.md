<!-- markdownlint-disable MD041 -->

## Context

`project-setup` requires `docs/manual/SETUP.md` as the single canonical manual
(ADR-002). The offline manual already exists separately and refers to the online
manual as an appendix.

## Goals / Non-Goals

**Goals:**

- Provide a minimum GitHub Copilot setup without optional agent sections.
- Keep the complete multi-agent setup available unchanged in content.
- Separate per-PC setup from per-project introduction.
- Allow each manual to be read and distributed alone.

**Non-Goals:**

- Change the supported tools, versions, or installation methods.
- Automate the Windows setup in CI.

## Decisions

### ADR-011: Split manuals by edition, network, and scope

ADR-011 supersedes ADR-002. Setup manuals are split into Lite and Full editions
for online and offline environments, and per-project steps move to separate
introduction manuals.

| File | Scope |
| --- | --- |
| `SETUP_ONLINE.md` | Online, Lite (GitHub Copilot only) |
| `SETUP_ONLINE_FULL.md` | Online, Full (all coding agents) |
| `SETUP_OFFLINE.md` | Offline, Lite (GitHub Copilot only) |
| `SETUP_OFFLINE_FULL.md` | Offline, Full (all coding agents) |
| `INIT_PROJECT_ONLINE.md` | Online project introduction |
| `INIT_PROJECT_OFFLINE.md` | Offline project introduction |

Alternative considered: keep one manual with optional sections. Rejected because
the Copilot-only reader must still skip most agent-specific steps.

### Self-contained manuals

Manuals state prerequisites as required commands and files instead of linking to
another manual. Shared steps are duplicated on purpose.

### OpenSpec and agent-browser move to setup

Both are installed globally once per PC, so they belong to the setup manuals.
The introduction manuals only add project files.

## Quality Attribute Design

- **QR-002:** All manuals keep user-scope installation without elevation.
- **QR-003:** Lint, link checking, and a search for cross-manual links verify the
  split.

## Lifecycle, Migration and Operations

The rename and all inbound link updates happen in one change. Rollback restores
`docs/manual/SETUP.md` from Git history.

## Risks / Trade-offs

- Duplicated steps can drift between manuals → apply step changes to every
  manual that contains the step and review the diff of all manuals together.
