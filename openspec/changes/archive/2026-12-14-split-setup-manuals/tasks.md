<!-- markdownlint-disable MD041 -->

## 1. Online manuals

- [x] 1.1 Create `SETUP_ONLINE_FULL.md` from `SETUP.md` without per-project
  steps, and move OpenSpec and agent-browser installation to step 5.
- [x] 1.2 Create `SETUP_ONLINE.md` limited to GitHub Copilot, then verify with
  `rg` that no other coding agent remains.
- [x] 1.3 Create `INIT_PROJECT_ONLINE.md` with Agent Skills, Graphify, OpenSpec,
  and the optional Pi package.

## 2. Offline manuals

- [x] 2.1 Create `SETUP_OFFLINE_FULL.md` without per-project steps.
- [x] 2.2 Create `SETUP_OFFLINE.md` limited to GitHub Copilot.
- [x] 2.3 Create `INIT_PROJECT_OFFLINE.md` using the offline assets.

## 3. References and verification

- [x] 3.1 Remove cross-manual references, use alert blocks for cautions, and
  update `README.md` (QR-003).
- [x] 3.2 Verify zero `markdownlint-cli2` findings and zero broken local links
  (QR-003).
- [x] 3.3 Update the public PRD/HLD text for ADR-011.
- [x] 3.4 Regenerate `docs/onenote/SETUP.one` from all six manuals.
