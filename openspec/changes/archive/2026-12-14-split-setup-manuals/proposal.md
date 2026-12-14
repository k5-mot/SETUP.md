<!-- markdownlint-disable MD041 -->

## Why

The single setup manual mixes six coding agents, per-PC setup, and per-project
introduction, so a contributor who needs only GitHub Copilot must skip many
optional sections. Manuals also refer to each other, so one manual cannot be
handed out or read alone.

## What Changes

- **BREAKING** Replace `docs/manual/SETUP.md` with `SETUP_ONLINE.md` (Lite)
  and `SETUP_ONLINE_FULL.md` (Full).
- Split the offline manual into `SETUP_OFFLINE.md` (Lite) and
  `SETUP_OFFLINE_FULL.md` (Full).
- Limit Lite manuals to GitHub Copilot (VS Code extensions and Copilot CLI);
  Full manuals keep every supported coding agent.
- Move per-project Agent Skills, Graphify, OpenSpec, and Pi package
  introduction into `INIT_PROJECT_ONLINE.md` and `INIT_PROJECT_OFFLINE.md`.
- Install OpenSpec and agent-browser once per PC in the setup manuals.
- Make every manual self-contained, without links to or step references from
  another manual, and use GitHub alert blocks for cautions.
- Update the README links and regenerate the OneNote edition.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `project-setup`: The documentation requirement changes from one canonical
  manual to Lite/Full setup manuals plus separate project introduction manuals.

## Impact

- Renames and adds Markdown files under `docs/manual/`.
- Updates `README.md`, `docs/onenote/SETUP.one`, and the public PRD/HLD text.
- Adds no runtime dependency and changes no code or API.

## Stakeholders and Lifecycle Impact

- **Acquisition:** Not applicable; no new supplier or dependency is acquired.
- **Supply:** Contributors receive a Lite manual for the minimum Copilot setup
  and a Full manual for all coding agents.
- **Transition:** Links to `docs/manual/SETUP.md` move to the new file names in
  the same change.
- **Operation:** Not applicable; the manuals are run manually and not in CI.
- **Maintenance:** Shared steps exist in several manuals; a change to one step
  must be applied to every manual that contains it.
- **Disposal:** `docs/manual/SETUP.md` is removed; its content survives in the
  Full online manual.

## Quality Considerations

- **QR-002 Compatibility:** The measure is setup commands requiring elevation in
  any manual, the target is zero, and verification is command review.
- **QR-003 Maintainability:** The measures are Markdown lint findings, broken
  local links, and cross-manual references, the target is zero for each, and
  verification is `markdownlint-cli2`, the local link checker, and `rg`.
- **Interaction capability:** Lite manuals contain no optional coding agent
  sections; verified by searching for the removed agent names.
- **Performance efficiency, Reliability, Security, Safety, Flexibility:** Not
  applicable; no executable behavior changes.
