# git-builder

An agent skill that sets up a new or existing Git repository with `issuectl` ticket tracking, grilled design questions, refusal hygiene, strictly human-sourced ADRs, frontmatter guard hooks, `Makefile` board targets, and a custom visual board + `/questions` deck tailored to the repo's development cycle.

## Install

### Using `skills` CLI (recommended)

```bash
# Install globally across your coding agents
npx skills add JonathanLStoff/git-builder -g

# Or install into a single repository
npx skills add JonathanLStoff/git-builder
```

### Manual install

Copy `skills/git-builder/` into your agent's skills directory:
- **Antigravity / universal**: `~/.agents/skills/git-builder/` or `<repo>/.agents/skills/git-builder/`
- **Claude Code**: `~/.claude/skills/git-builder/` or `<repo>/.claude/skills/git-builder/`

## Usage

Inside a new or existing repository, tell your agent:

> Use `git-builder` to set up this repo.

`git-builder` will:
1. **Inspect your environment first** (git state, existing files, stack, global `issuectl`, global `grilling`).
2. **Grill you before writing files** on the repo's purpose, dev cycle/statuses, custom board layout & preferred script language, and ADR policy.
3. **Pitch edits per file** for any files that already exist and wait for your approval before touching them.
4. **Bootstrap tooling**:
   - `issuectl init` + `issuectl skill install` + `.agents/hooks/issuectl_guard.py` (blocks direct YAML frontmatter edits)
   - Matt Pocock's `grilling` skill (`mattpocock/skills`)
   - `AGENTS.md` (with thin `CLAUDE.md` and `GEMINI.md` pointers): `issuectl` rules, `Every Ticket Is Grilled`, `Decision & Refusal Hygiene`, `No Stubs / Strict Intention Gate`, `Non-Interactive Shell & Conservative Git`, and agent-organized, strictly human-sourced `docs/adr/`
   - A custom `scripts/issues/board.<ext>` (live `/` board tailored to your dev cycle + interactive `/questions` deck for answering `❓`/`➡️` grilled tickets) and cross-platform `make board` / `make board-html` targets

## Prerequisites

- [`issuectl`](https://github.com/jarimustonen/issuectl): `brew install jarimustonen/issuectl/issuectl` or `cargo install issuectl`
- Python 3.8+ (default for `board.py` and `issuectl_guard.py`, or translate the board script to your repo's language during setup)
- `make` (optional convenience wrapper for `make board` / `make board-html`)
- `npx` (for installing `mattpocock/skills` `grilling`)

## Repository Layout

```text
skills/git-builder/
├── SKILL.md                     # Main agent runbook
├── references/
│   ├── grilling-setup.md        # Interactive grilling rounds & per-file pitch
│   ├── board-guide.md           # Board API, /questions contract, visual & language tailoring
│   └── issuectl-rules.md        # Schema & transition customization guide
└── templates/
    ├── AGENTS.md.tmpl           # Modular agent instructions
    ├── CLAUDE.md.tmpl           # Thin @AGENTS.md pointer
    ├── GEMINI.md.tmpl           # Thin @AGENTS.md pointer
    ├── Makefile.tmpl            # Cross-platform board & board-html targets
    ├── board_template.py        # Lean Python stdlib backend + API skeleton
    ├── issuectl_guard.py        # PreToolUse hook blocking YAML frontmatter hand-edits
    ├── hooks.json.tmpl          # Hook registration template
    ├── adr_readme.md.tmpl       # Human-sourced ADR index template
    └── adr_entry.md.tmpl        # Individual ADR template
```

## License

MIT
