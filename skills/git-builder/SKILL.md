---
name: git-builder
description: >-
  Manual only. Invoke ONLY when explicitly called by name (git-builder,
  /git-builder, or $git-builder). Scaffold a new repository or retrofit an
  existing repository with issuectl ticket tracking, grilled-ticket workflows,
  refusal hygiene, human-sourced ADRs, frontmatter guard hooks, Makefile board
  targets, a custom visual board + /questions answering app, and a rel-*
  GitHub Actions build & release pipeline tailored to the repository's
  application type and development cycle.
disable-model-invocation: true
---

# git-builder

Set up a new or already-initialized repository with a disciplined agent-and-human workflow: `issuectl` tickets, grilled design questions, refusal hygiene, strictly human-sourced ADRs, frontmatter-protection hooks, and a custom board + `/questions` UI tailored to how the repo is actually built.

## Phase 0: Inspect the Environment First (Facts, Never Guess)

Before asking the user anything, gather facts from the filesystem and shell:

1. **Repo state**: Check `git rev-parse --is-inside-work-tree` and whether these files already exist:
   `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `Makefile`, `issues/.schema.yaml`, `.issuectl/transitions.yaml`, `.agents/hooks.json`, `docs/adr/README.md`, `scripts/issues/`, `.github/workflows/`.
2. **Project stack**: Detect languages/build tools (`Cargo.toml`, `package.json`, `pyproject.toml`, `go.mod`, `CMakeLists.txt`, `*.ino`, etc.) to inform sensible defaults for workflow stages and the board script language.
3. **Global tools**:
   - Check if `issuectl` is already installed globally (`issuectl --version`).
   - Check if Matt Pocock's `grilling` skill is already installed globally (`~/.agents/skills/grilling/SKILL.md`, `~/.claude/skills/grilling/SKILL.md`, or `~/.gemini/config/skills/grilling/SKILL.md`) and whether it exists repo-locally (`.agents/skills/grilling/SKILL.md`).

Never ask the user for any fact you can detect here.

## Phase 1: Grill the User Before Writing Any Files

Always open with an interactive grilling round using [grilling-setup.md](./references/grilling-setup.md). Do **not** generate files until the user confirms the setup decisions:

1. **Purpose & dev cycle**: What is the repo building and how does work flow from idea to shipped (e.g. hardware flashing/lab verification, mobile/web release, CLI/library, content pipeline)? Tailor `issuectl` statuses, transitions, and board columns to fit—never force a rigid layout.
2. **Board visuals & views**: How should the board look and group work (columns, swimlanes, priority badges, filters, dark/light default, static snapshot)?
3. **Board script language**: Default to the lean Python 3.8+ stdlib template ([board_template.py](./templates/board_template.py)), or offer to translate the exact API + `/questions` contract into the repo's primary language (Node.js, Go, Rust, etc.).
4. **ADR & comment policy**: Grill on `docs/adr/` + `No Comments in Code` (default: agent-organized `docs/adr/` where **every ADR decision is strictly human-sourced**—never AI-invented), in-ticket `## Decision`, or none.
5. **Global vs. project-local `grilling`**: Report what Phase 0 found; if `grilling` is already global, ask whether to also install it project-local so collaborators get it automatically.
6. **`rel-*` GitHub Actions release pipeline**: Ask what targets/artifacts should build and publish when pushing to a `rel-*` branch or tag (dependent on app type: CLI, desktop/mobile, web, library, firmware), GitHub-hosted vs. self-hosted runners, and publish destinations.

## Phase 2: Existing-Repo Per-File Pitch (Mandatory Confirmation Gate)

If the target directory is already initialized and any target file (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `Makefile`, `.agents/hooks.json`, `issues/.schema.yaml`, `.issuectl/transitions.yaml`, `.github/workflows/release.yml`) already exists:

1. Read each existing file first.
2. For **each existing file**, pitch the exact proposed additions/changes (section names, targets, or hook entries) and ask for explicit approval **per file**.
3. Only modify files the user approves. Never silently overwrite existing project instructions, build rules, or hooks.

## Phase 3: Bootstrap Tools, Skills & Guard Hook

1. **Git**: Run `git init` only if the directory is not yet a git repository and the user wants one initialized.
2. **`issuectl`**:
   - If `issuectl` is installed and `issues/.schema.yaml` is missing: run `issuectl init`.
   - Run `issuectl skill install` to install `/issue`, `/issue-new`, and `/issue-intake`.
   - Tailor `issues/.schema.yaml` and `.issuectl/transitions.yaml` to the workflow settled in Phase 1 using [issuectl-rules.md](./references/issuectl-rules.md).
   - If `issuectl` is **not** installed globally: print the install commands (`brew install jarimustonen/issuectl/issuectl` or `cargo install issuectl`), continue with the rest of the scaffold, and list `issuectl init && issuectl skill install` as a post-install step.
3. **Matt Pocock's `grilling` skill**:
   - Install project-local (or global if requested) with:
     `npx skills add mattpocock/skills --skill grilling -y`
     (pass `-g` only if the user chose global install and it was missing).
   - If `npx` is unavailable or offline, print the command for the user to run later and continue cleanly.
4. **Frontmatter guard hook**:
   - Copy [issuectl_guard.py](./templates/issuectl_guard.py) to `.agents/hooks/issuectl_guard.py`.
   - Create or merge `.agents/hooks.json` from [hooks.json.tmpl](./templates/hooks.json.tmpl) so direct hand-edits to YAML frontmatter in `issues/*/item.md` are blocked in Antigravity and Claude Code while editing the markdown body remains allowed.

## Phase 4: Write Agent Instructions & ADR Scaffold

1. Compose `AGENTS.md` using [AGENTS.md.tmpl](./templates/AGENTS.md.tmpl), filling in the repo name, tailored `issuectl` status table, and the Phase 1 choices:
   - `Issue Tracker: issuectl` (CLI quick reference, mutation rules, hierarchy, status columns, board usage)
   - `Every Ticket Is Grilled` (`## Design questions` with `❓` / `➡️`, `## Decided`, never start a ticket with open questions)
   - `Decision & Refusal Hygiene` (refused code is strictly read-only; never persist refusals in code, docs, or `issuectl`; state refusals in chat only)
   - `Feasibility` + `No Stubs, No Placeholders, & Strict Intention Gate`
   - `Non-Interactive Shell Commands` + `Conservative Git Profile & Session Completion`
   - `ADR & Comment Policy` (when enabled: `No Comments in Code` + `docs/adr/NNNN-<slug>.md` maintained and indexed by the agent, **strictly limited to decisions stated or approved by a human—never AI-discovered or AI-invented decisions**)
2. Write thin pointers `CLAUDE.md` and `GEMINI.md` from [CLAUDE.md.tmpl](./templates/CLAUDE.md.tmpl) and [GEMINI.md.tmpl](./templates/GEMINI.md.tmpl) referencing `@AGENTS.md` so rules have a single source of truth.
3. If `docs/adr/` was chosen, create `docs/adr/README.md` from [adr_readme.md.tmpl](./templates/adr_readme.md.tmpl) and keep [adr_entry.md.tmpl](./templates/adr_entry.md.tmpl) as the ADR format reference.

## Phase 5: Build the Tailored Board, `/questions` Deck & `Makefile`

Read [board-guide.md](./references/board-guide.md) before writing code.

1. Start from [board_template.py](./templates/board_template.py) (or translate its HTTP API, transition-path stepper, and `❓`/`➡️` question parser into the language chosen in Phase 1).
2. Implement **two views** in `scripts/issues/board.<ext>`:
   - **`/` (Board)**: Custom HTML/CSS/JS designed specifically for the repo's dev cycle (matching the agreed columns/statuses, filters, drag-and-drop status moves, card detail drawer, status dropdown, comment box, and delete-with-reference-cleanup).
   - **`/questions` (Question Answering Deck)**: Interactive queue of open tickets containing `❓` questions—shows Description + prior Answers alongside parsed `❓` / `➡️` ("Proposed:") cards, pre-fills `Q1:\n\nQ2:` reply template, posts via `issuectl note`, advances on `Ctrl+Enter`, and tracks answered open tickets in a sidebar.
3. Support `serve` (live polling every ~2s, default `127.0.0.1:7878`, overridable via `BOARD_HOST`, `BOARD_PORT`, `NO_BROWSER=1`) and `html` (one-off static snapshot).
4. Create or merge `Makefile` targets (`make board`, `make board-html`) from [Makefile.tmpl](./templates/Makefile.tmpl), adapting the runner variable to the chosen script language and preserving cross-platform Windows + macOS/Linux compatibility.
5. **GitHub Actions `rel-*` build & release workflow** (unless skipped in Phase 1): Read [release-pipeline.md](./references/release-pipeline.md) and adapt [release.yml.tmpl](./templates/release.yml.tmpl) into `.github/workflows/release.yml` tailored to the repo's application type, target platforms, runner choice, and publish destinations (`main`/PR → fast CI; `rel-*` branch or tag → full build & release; `workflow_dispatch` → `all` or standalone stage).

## Phase 6: Verify & Hand Off

Run lightweight checks (no new test suite unless asked):

1. `issuectl doctor` (if `issuectl` is installed).
2. Syntax-check the generated scripts (e.g. `python -m py_compile scripts/issues/board.py .agents/hooks/issuectl_guard.py`, or the equivalent compiler/checker for the chosen language) and validate `.github/workflows/release.yml` YAML syntax if created.
3. Smoke-test snapshot generation: `make board-html NO_BROWSER=1` (when `issuectl` is installed).
4. Report every created/updated file and end with `make board` so the user can open the live board and `/questions` deck immediately.
