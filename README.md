<div align="center">

# 🛠️ git-builder

### Turn any new or existing Git repository into a disciplined, agent-ready engineering workspace.

[![Skills CLI](https://img.shields.io/badge/skills-npx%20skills%20add-111827?style=for-the-badge&logo=terminal&logoColor=white)](https://github.com/JonathanLStoff/git-builder)
[![issuectl](https://img.shields.io/badge/tracker-issuectl-3c64d8?style=for-the-badge)](https://github.com/jarimustonen/issuectl)
[![Manual Only](https://img.shields.io/badge/invocation-manual--only-7a56d6?style=for-the-badge)](#manual-only-by-design)
[![License: MIT](https://img.shields.io/badge/license-MIT-2e9e6b?style=for-the-badge)](./LICENSE)

*Built for **Antigravity**, **Claude Code**, **Codex**, and **Gemini CLI** — zero bloat in your context window until you call it.*

[Quick Install](#-quick-install) · [How It Works](#-how-it-works) · [What Gets Built](#-what-gets-built) · [Board & `/questions`](#-tailored-board--questions-deck) · [Layout](#-repository-layout)

</div>

---

## ✨ Why `git-builder`?

Most repo templates dump rigid boilerplate on top of your project and walk away. **`git-builder` interviews you first**, inspects what you already have, and builds a workflow around how *your* project actually ships:

- **No silent overwrites** — on existing repos, it pitches proposed edits **file-by-file** and waits for approval.
- **No rigid Kanban clones** — it ships a lean backend template (translatable to your repo's language) and designs a custom board around your dev cycle.
- **Zero-token footprint when idle** — marked `disable-model-invocation: true` so it stays out of context until you explicitly invoke `/git-builder`.

---

## ⚡ Quick Install

```bash
# Install globally across your coding agents (recommended)
npx skills add JonathanLStoff/git-builder -g

# Or install into a single repository
npx skills add JonathanLStoff/git-builder
```

> [!TIP]
> Invoke it explicitly inside any new or existing repository with **`/git-builder`** (or ask your agent to run the `git-builder` skill).

<details>
<summary><strong>Manual install paths (without <code>npx</code>)</strong></summary>

Copy `skills/git-builder/` into your agent's skills directory:

| Agent | Global Path | Project Path |
| :--- | :--- | :--- |
| **Universal / Antigravity / Codex** | `~/.agents/skills/git-builder/` | `<repo>/.agents/skills/git-builder/` |
| **Claude Code** | `~/.claude/skills/git-builder/` | `<repo>/.claude/skills/git-builder/` |
| **Gemini CLI** | `~/.gemini/config/skills/git-builder/` | `<repo>/.agents/skills/git-builder/` |

</details>

---

## 🧭 How It Works

```mermaid
flowchart LR
    A["🔍 Phase 0<br/>Inspect Repo &<br/>Global Tools"] --> B["🔥 Phase 1<br/>Grilling Round<br/>Purpose · Cycle · ADRs"]
    B --> C{"Existing<br/>Files?"}
    C -- Yes --> D["📋 Phase 2<br/>Per-File Pitch &<br/>Approval"]
    C -- No --> E["⚙️ Phase 3–5<br/>Bootstrap Tools,<br/>Rules & Custom Board"]
    D --> E
    E --> F["✅ Phase 6<br/>Verify & Run<br/>make board"]
```

1. **Checks facts first** — detects git status, stack, existing files, global `issuectl`, and global `grilling` before asking a single question.
2. **Grills you on the workflow** — asks your repo's purpose, ticket stages, visual board preferences, preferred script language, and ADR policy.
3. **Pitches per-file changes** — never clobbers an existing `AGENTS.md`, `Makefile`, or `.agents/hooks.json` without your explicit sign-off per file.
4. **Builds & verifies** — wires up `issuectl`, Matt Pocock's `grilling` skill, guard hooks, `AGENTS.md`, custom `board` + `/questions` app, and `Makefile`, then syntax-checks and runs `issuectl doctor`.

---

## 🧱 What Gets Built

| Pillar | What `git-builder` Configures |
| :--- | :--- |
| **🎫 Git-Native Tickets (`issuectl`)** | Runs `issuectl init` & `issuectl skill install` (`/issue`, `/issue-new`, `/issue-intake`) and tunes `issues/.schema.yaml` + `.issuectl/transitions.yaml` to your dev cycle. |
| **🔒 Frontmatter Guard Hook** | Installs `.agents/hooks/issuectl_guard.py` + `.agents/hooks.json` so agents cannot hand-edit YAML frontmatter in `issues/*/item.md` while keeping markdown body edits open. |
| **🔥 Every Ticket Is Grilled** | Installs Matt Pocock's [`grilling`](https://github.com/mattpocock/skills) skill (checking global installs first) and requires `❓` / `➡️` `## Design questions` on every ticket before coding begins. |
| **🛡️ Refusal & Quality Hygiene** | Single-source `AGENTS.md` (with thin `CLAUDE.md` & `GEMINI.md` `@AGENTS.md` pointers) enforcing read-only refused code, chat-only refusals, no stubs/placeholders, strict intention gate before closing, non-interactive shell flags, and conservative git defaults. |
| **📐 Human-Sourced ADRs** | Optional `docs/adr/NNNN-<slug>.md` + `No Comments in Code`: the agent organizes, numbers, and indexes ADRs, **strictly limited to decisions explicitly stated or approved by a human** — never AI-invented policies. |
| **📊 Custom Board + `/questions`** | Generates a dev-cycle-tailored live board (`/`) and interactive question-answering deck (`/questions`) wired to cross-platform `make board` and `make board-html`. |
| **🚀 `rel-*` CI & Release Pipeline** | Generates a tailored `.github/workflows/release.yml` matched to your app type (CLI, desktop/mobile, web, library, firmware): `main`/PR runs fast CI, pushing a `rel-*` branch or tag builds and publishes the release, and `workflow_dispatch` supports single-stage retries. |

---

## 📊 Tailored Board & `/questions` Deck

Instead of shipping a giant one-size-fits-all HTML blob, `git-builder` uses a lean stdlib Python backend skeleton ([`board_template.py`](./skills/git-builder/templates/board_template.py)) — or translates the same contract into **Node.js, Go, Rust, or your repo's native stack** — and generates two live views:

- **`/` (Live Board)** — custom columns, swimlanes, filters, drag-and-drop status transitions (auto-stepping through `.issuectl/transitions.yaml`), detail drawer, commenting, and reference-safe ticket deletion.
- **`/questions` (Grilling Deck)** — automatically surfaces every open ticket with unanswered `❓` questions, renders each `➡️` recommendation as **Proposed**, pre-fills `Q1: / Q2:`, posts answers via `issuectl note`, and advances with `Ctrl+Enter`.

```bash
make board                                   # Live board + /questions at http://127.0.0.1:7878
BOARD_HOST=0.0.0.0 BOARD_PORT=8080 make board  # Expose on LAN / custom port
make board-html                              # One-off static HTML snapshot
```

---

## 🧠 Manual-Only by Design

`git-builder` sets `disable-model-invocation: true` in its `SKILL.md` frontmatter. Installing it globally costs **zero context tokens** during normal coding sessions — it only loads when you explicitly call `/git-builder`.

---

## 📋 Prerequisites

| Tool | Purpose | Install |
| :--- | :--- | :--- |
| **`issuectl`** | Git-native markdown issue tracker | `brew install jarimustonen/issuectl/issuectl` or `cargo install issuectl` |
| **Python 3.8+** | Default runtime for `board.py` & `issuectl_guard.py` *(or translate board to your stack)* | Pre-installed on macOS/Linux; `winget install Python.Python.3.12` on Windows |
| **`make`** *(optional)* | Convenience wrapper for `make board` / `make board-html` | `xcode-select --install` / `winget install ezwinports.make` |
| **`npx`** *(optional)* | Installs Matt Pocock's `grilling` skill from `mattpocock/skills` | Bundled with [Node.js](https://nodejs.org) |

---

## 📁 Repository Layout

<details>
<summary><strong>Click to expand directory tree</strong></summary>

```text
git-builder/
├── README.md
├── LICENSE
└── skills/
    └── git-builder/
        ├── SKILL.md                     # Main agent runbook (manual-only)
        ├── references/
        │   ├── grilling-setup.md        # Interactive grilling rounds & per-file pitch
        │   ├── board-guide.md           # Board API, /questions contract, visual & language guide
        │   ├── issuectl-rules.md        # Schema & transition customization guide
        │   └── release-pipeline.md      # rel-* GitHub Actions tailoring by app type
        └── templates/
            ├── AGENTS.md.tmpl           # Modular agent instructions
            ├── CLAUDE.md.tmpl           # Thin @AGENTS.md pointer
            ├── GEMINI.md.tmpl           # Thin @AGENTS.md pointer
            ├── Makefile.tmpl            # Cross-platform board & board-html targets
            ├── board_template.py        # Lean Python stdlib backend + API skeleton
            ├── issuectl_guard.py        # PreToolUse hook blocking YAML frontmatter edits
            ├── hooks.json.tmpl          # Hook registration template
            ├── release.yml.tmpl         # rel-* CI & Release GitHub Actions skeleton
            ├── adr_readme.md.tmpl       # Human-sourced ADR index template
            └── adr_entry.md.tmpl        # Individual ADR template
```

</details>

---

<div align="center">

MIT © 2026 [Jonathan Stoff](https://github.com/JonathanLStoff)

</div>
