<!-- markdownlint-disable MD041 -->

## MODIFIED Requirements

### Requirement: Setup documentation separates required and optional tools

The project MUST provide Lite and Full Windows setup manuals for online and
offline environments under `docs/manual/`. Lite manuals MUST limit coding agents
to GitHub Copilot. Per-project introduction MUST be provided in separate
manuals. Each manual MUST be self-contained and MUST NOT refer to procedures in
another manual. This requirement incorporates ADR-011, which supersedes ADR-002.

#### Scenario: Choose the minimum setup

- **WHEN** a contributor needs only the required project tools
- **THEN** `SETUP_ONLINE.md` or `SETUP_OFFLINE.md` provides a complete
  procedure with GitHub Copilot as the only coding agent
- **THEN** optional coding agents do not become minimum prerequisites

#### Scenario: Choose optional tools

- **WHEN** a contributor needs the additional supported coding agents
- **THEN** `SETUP_ONLINE_FULL.md` or `SETUP_OFFLINE_FULL.md` provides a
  complete procedure including them
- **THEN** the Full manual can be followed without the Lite manual

#### Scenario: Introduce a project

- **WHEN** a contributor adds Agent Skills and OpenSpec to a project
- **THEN** `INIT_PROJECT_ONLINE.md` or `INIT_PROJECT_OFFLINE.md` provides the
  procedure
- **THEN** no setup manual contains per-project steps

#### Scenario: Read a manual alone

- **WHEN** a reader opens any manual under `docs/manual/`
- **THEN** the manual contains no link to and no step reference from another
  manual
