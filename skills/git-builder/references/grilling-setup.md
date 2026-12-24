# Grilling Setup Script (`git-builder`)

Run this interview **before writing any files**. Follow the `grilling` skill format: number each question (`❓ **Q1**`), provide options, state a recommended answer (`➡️`), and word every question so `"yes"` accepts the recommendation.

Always inject the **facts you detected in Phase 0** (git status, existing files, detected stack, global `issuectl` version, global/local `grilling` status) into the questions so you never ask the user for facts you already know.

---

## Round 1 Frontier (Core Setup)

Ask all independent decisions in one round:

```markdown
❓ **Q1** - **Repo purpose & dev cycle**: Briefly, what does this repo build and what stages does a ticket pass through?
Based on `<detected stack>`, I recommend this workflow:
- Option A: `open` → `in-progress` → `testing` → `done`/`fixed` (plus triage: `untriaged`, `needs-info`, `deferred`)
- Option B: Custom stages tailored to your cycle (e.g. `design` → `build` → `hw-verify` → `done`, or `spec` → `implement` → `review` → `done`)

➡️ Yes — use Option A (or tell me your repo's purpose & stages and I'll tailor both `issuectl` transitions and the board columns to match).

---

❓ **Q2** - **Board visuals & layout**: How should the live board (`/`) organize and display work?
- Option A: Column Kanban matching your workflow stages, with epic/type/label filters, search, priority badges, blocked chips, slide-over detail drawer, and drag-and-drop moves
- Option B: Swimlanes grouped by epic/component/milestone, or a compact list/table view with stage pills
- Option C: Custom visual layout or color/density preference (describe what helps you scan work fastest)

➡️ Yes — use Option A, customized with your repo's columns and filters (plus the `/questions` deck for answering grilled tickets).

---

❓ **Q3** - **Board & `/questions` script language**: Should `scripts/issues/board` use zero-dependency Python 3.8+ (adapted from `templates/board_template.py`), or be translated into your repo's primary stack?
- Option A: Python 3.8+ stdlib (`scripts/issues/board.py`) — zero dependencies, works on Windows/macOS/Linux
- Option B: Translate the same HTTP API + `/questions` contract into `<detected repo language, e.g. Node.js / Go / Rust>`

➡️ Yes — use Option A (zero-dependency Python 3.8+ stdlib).

---

❓ **Q4** - **ADR & code-comment policy**: How should architectural decisions and code comments work here?
- Option A: **Agent-managed `docs/adr/` + No Comments in Code** — the agent numbers, organizes, and indexes `docs/adr/NNNN-<slug>.md`, **strictly limited to decisions explicitly stated or approved by a human** (never AI-invented decisions); tautology comments are deleted and excuses/workarounds go into `issuectl`
- Option B: **In-ticket `## Decision` sections** — no `docs/adr/` folder; human-approved decisions live inside the issue body
- Option C: **No ADR or comment-ban policy** — keep only the refusal hygiene and `issuectl` rules

➡️ Yes — use Option A (agent-organized, strictly human-sourced `docs/adr/` + No Comments in Code).

---

❓ **Q5** - **`grilling` skill & `issuectl` bootstrap**: `<State Phase 0 findings: e.g., "issuectl 0.21.0 is installed globally; grilling is already installed globally at ~/.agents/skills/grilling">`. Should we:
- Option A: Run `issuectl init` (if needed) + `issuectl skill install`, add `.agents/hooks/issuectl_guard.py`, and install Matt Pocock's `grilling` skill project-local (`npx skills add mattpocock/skills --skill grilling -y`) so clones get it automatically
- Option B: Same as A, but rely on the existing global `grilling` install instead of adding a project-local copy

➡️ Yes — use Option A (or Option B if this is a solo repo and global `grilling` is already installed).

---

❓ **Q6** - **GitHub Actions `rel-*` build & release pipeline**: Should we generate `.github/workflows/release.yml` tailored to `<detected app type>` where pushing to `main`/PR runs fast CI and pushing a `rel-*` branch or tag runs the full build & release pipeline (plus `workflow_dispatch` single-stage retries)?
- Option A: GitHub-hosted runners (`ubuntu-latest`/`macos-latest`/`windows-latest`) → build `<detected app type>` artifacts → publish to GitHub Releases
- Option B: Custom targets, self-hosted runners, or extra publish steps (npm / PyPI / Crates / App Store / Play Store / GitHub Pages — tell me which)
- Option C: Skip GitHub Actions workflow

➡️ Yes — use Option A tailored to `<detected app type>`.
```

---

## Round 2 Frontier (Existing-Repo Per-File Pitch)

Skip this round on a brand-new empty repo. On an already-initialized repo, inspect every conflicting file first and pitch **exact changes per file**:

```markdown
❓ **Q7** - **Existing files — approve changes per file**: These files already exist in the repo. Reply `all yes` or approve/reject by file letter:
- **A. `AGENTS.md`**: Append `issuectl`, `Every Ticket Is Grilled`, `Decision & Refusal Hygiene`, `No Stubs / Strict Intention Gate`, `Non-Interactive Shell & Conservative Git`, and `<chosen ADR policy>` sections (keeping all existing project rules untouched)
- **B. `CLAUDE.md` / `GEMINI.md`**: `<State whether creating new thin @AGENTS.md pointers or adding an @AGENTS.md link to existing files>`
- **C. `Makefile`**: Add cross-platform `board` and `board-html` targets (plus help lines) at the bottom without changing existing targets
- **D. `.agents/hooks.json`**: Merge the `issuectl-guard` `PreToolUse` entry alongside existing hooks
- **E. `issues/.schema.yaml` & `.issuectl/transitions.yaml`**: `<Keep as-is OR list exact status/type additions>`
- **F. `.github/workflows/release.yml`**: `<Create new rel-* workflow OR list exact additions to existing workflow>`

➡️ Yes — apply all pitched file updates above.
```

Only proceed to Phase 3 after the user confirms every open question.
