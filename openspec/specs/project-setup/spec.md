# project-setup Specification

## Purpose

Define a reproducible Windows setup contract that works without elevation and
keeps optional tools separate from the minimum project setup.

## Requirements

### Requirement: Setup uses ordinary user permissions

The project setup MUST run in a non-elevated PowerShell session and MUST use
WinGet with `--scope user` when the package supports user scope. This
requirement incorporates ADR-001.

For quality requirement QR-002 (compatibility), the measure is the number of
minimum setup commands requiring elevation, the target is zero, the condition
is a clean supported Windows user environment, and the verification method is
a command review and setup dry run.

#### Scenario: Install a user-scoped package

- **WHEN** a maintainer follows the minimum setup instructions
- **THEN** each supported WinGet install command includes `--scope user`
- **THEN** the procedure does not require an elevated PowerShell session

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

### Requirement: Project Agent Skills use one canonical location

Project-specific Agent Skills MUST reside under `.agents/skills/` and MUST NOT
be duplicated under `.github/` or `.roo/`. This requirement incorporates
ADR-003.

#### Scenario: Add or migrate a project skill

- **WHEN** a maintainer adds or migrates a project-specific Agent Skill
- **THEN** the skill exists under `.agents/skills/<skill-name>/`
- **THEN** no duplicate copy is added under `.github/` or `.roo/`

### Requirement: Only repository-owned skills are tracked

The repository MUST track exactly `generate-prd`, `generate-hld`,
`markdown2docx` under `.agents/skills/`, plus the local `.gitignore`. Every
other locally installed Skill MUST be ignored and MUST NOT be removed from a
developer's working directory merely to untrack it.

For quality requirement QR-007 (maintainability), the measure is the number of
tracked repository-owned Skill directories, the target is three, the condition
is every repository status check, and the verification method is the Git index
and `.agents/skills/.gitignore` inspection.

#### Scenario: A third-party skill exists locally

- **WHEN** Git evaluates a Skill outside the three repository-owned names
- **THEN** `.agents/skills/.gitignore` excludes it from repository tracking
- **THEN** the local Skill remains available on the developer's filesystem

#### Scenario: A repository-owned skill changes

- **WHEN** a maintainer edits one of the three repository-owned Skills
- **THEN** Git reports that change as trackable

#### Scenario: The retired Git wrapper remains installed locally

- **WHEN** `openspec-git-workflow` remains in a developer's local Skill directory
- **THEN** Git ignores it as a non-repository-owned Skill
- **THEN** the repository contains no tracked file for that Skill

### Requirement: Standard setup excludes MCP

The standard setup procedures MUST NOT install or configure a Model Context
Protocol (MCP) integration. A consuming project MUST make its own explicit
decision before introducing MCP. This requirement incorporates ADR-004.

#### Scenario: Complete the canonical setup

- **WHEN** a contributor completes the required setup or an optional procedure
- **THEN** no MCP server or MCP client configuration is installed
- **THEN** the setup succeeds without MCP credentials or endpoints
