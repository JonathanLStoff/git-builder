# Board & `/questions` Design Guide

`git-builder` does **not** force a rigid hardcoded HTML template. Instead, use [board_template.py](../templates/board_template.py) as the lean backend/API foundation (or translate it into the user's chosen language) and generate a visual UI tailored to the repo's development cycle.

---

## 1. Backend & API Contract (Language-Agnostic)

Whether written in Python (`scripts/issues/board.py`), Node.js (`scripts/issues/board.mjs`), Go, or Rust, the server MUST implement this contract against `issuectl`:

| Endpoint / Mode | Behavior |
| --- | --- |
| `serve [--host H] [--port N]` | Serves live HTTP server (default `127.0.0.1:7878`, env `BOARD_HOST`, `BOARD_PORT`, `NO_BROWSER=1`). Prints local URL (and LAN IP when `host` is `0.0.0.0`). |
| `html` | Generates a self-contained static HTML snapshot in the OS temp directory (`<repo>-board.html`) with live-mutation controls disabled, prints its path, and opens it unless `NO_BROWSER=1`. |
| `GET /` | Serves the custom Board HTML page with initial JSON seed embedded (`<script id="seed" type="application/json">`). |
| `GET /questions` | Serves the interactive Question Answering Deck HTML page with initial JSON seed + `owner_slug` (slugified `git config user.name`, fallback `"owner"`). |
| `GET /api/issues` | Returns `{issues, generated, stamp}` (cached by `(file_count, max_mtime)` under `issues/**/item.md`; refreshed via `issuectl --json ls --all`). |
| `POST /api/issue/move` | Body `{slug, status}`. Normalizes bug vs. non-bug closing statuses (`bug` → `fixed`, non-bug → `done`). Tries `issuectl update <slug> --status <status>` first; if rejected by `.issuectl/transitions.yaml`, computes the shortest valid BFS path through the transition graph and steps through it. |
| `POST /api/issue/comment` | Body `{slug, text}`. Runs `issuectl note <slug> --as <owner_slug> --stdin` with `text` on stdin. |
| `POST /api/issue/delete` | Body `{slug}`. Cleans references from other issues (`--remove-blocked-by`, `--remove-related`, `--no-epic`, `--clear-field parent`), then deletes `issues/<slug>`. |

### Safety Requirements
- Validate `slug` against path traversal (reject empty, `/`, `\`, `..`).
- Escape `</` as `<\/` when embedding JSON seed into `<script>` tags.
- Build DOM with `document.createElement` / `textContent` (never `innerHTML` on untrusted issue text).
- Keep all external assets zero-dependency (inline CSS/JS, system font stack, `prefers-color-scheme: dark` support).

---

## 2. Tailoring the Visual Board (`/`) to the Dev Cycle

Match the board UI to what the user described in Phase 1:

- **App / Web / Mobile repos**: Columns `Open | In progress | Testing | Closed | Other`, epic/type/label filters, hide epics/stories toggle, priority chips (`high` highlighted), `blocked` chip when any open `blocked_by` exists.
- **Hardware / Firmware repos**: Consider columns `Open | Building | On-Hardware Test | Closed | Triage`, plus quick chips for target board/bus labels (`esp32`, `ble`, `rf`, `pcb`).
- **Multi-module / Porting / Pipeline repos**: Consider swimlanes or a top selector by module/milestone with progress bars per epic/stage, plus quick jump to blocked items.
- **Research / Content / Library repos**: Consider `Ideas / Untriaged | Spec & Grilling | Active | Review | Closed`, highlighting tickets with open `❓` questions right on the card!

Recommended interactive ergonomics for `/`:
- Drag-and-drop cards across columns (triggers `/api/issue/move`) + status dropdown inside the slide-over detail drawer.
- Poll `/api/issues` every 2 seconds, re-rendering only when `stamp` changes, preserving scroll positions and typed comment drafts across refreshes.
- Slide-over detail panel showing slug, title, status dropdown, Delete button (with confirm dialog), metadata links (`epic`, `parent`, `blocked_by`, `blocks`, `related`, `children`), body preview, and a comment box (`Ctrl+Enter` sends).
- Prominent header link to `/questions` (ideally with an unread count badge of open tickets needing answers!).

---

## 3. Question Answering Deck (`/questions`) Contract

Every generated board MUST include `/questions` (linked from `/`) so the human can rapidly answer grilled tickets (`## Design questions`):

1. **Deck filter**: Open (non-closing status) tickets whose body contains `❓` and is **not yet answered** in the current round.
2. **Round detection (`pending(body)`)**: Slice the body after the latest comment header authored by `@<owner_slug>` (`### ... @<owner_slug>`). If a new round of `❓` appears after the owner's last comment, the ticket automatically re-enters the deck.
3. **Answered detection**: A ticket counts as answered when either:
   - Saved in `localStorage` (`<repo>-q-history`) with `qCount >= current qCount`, OR
   - No `❓` remains in `pending(body)`, OR
   - `pending(body)` contains a line starting with `Answered` or `## Decided` after the latest `❓`.
   - Note: `➡️` lines are the agent's **Proposed** recommendations, never a completed human answer.
4. **Parsing**:
   - Left column: Ticket `## Description` (or intro text before the first `❓`) + yellow callout showing the owner's previous answer/comment if viewing an answered ticket.
   - Right column: One card per `❓` block split on `➡️` into question text + `Proposed:` recommendation. If parsing yields zero cards, show a read-only raw markdown textarea fallback so nothing is ever hidden.
5. **Answering flow**:
   - Pre-fill the reply textarea with `Q1: \n\nQ2: ...` (matching the parsed question count), preserving unsent drafts per slug across live refreshes.
   - `Comment & next →` button (and `Ctrl+Enter` / `Cmd+Enter`) posts to `/api/issue/comment`, records in history, refreshes, and advances to the next unanswered ticket.
   - Arrow keys (`←` / `→`, when not focused in an input) navigate the deck.
   - Right sidebar lists **Answered (open tickets)** so the user can revisit or amend any prior answer.

---

## 4. Translating to Another Language

If the user picks Node.js, Go, Rust, etc. in Phase 1:
- Keep the exact same CLI (`serve --host --port`, `html`), env vars (`BOARD_HOST`, `BOARD_PORT`, `NO_BROWSER`, `ISSUECTL`), HTTP routes, transition BFS stepper, and `/questions` parsing rules from [board_template.py](../templates/board_template.py).
- Prefer standard library HTTP/process APIs (`node:http` + `node:child_process`, Go `net/http` + `os/exec`) so the board script needs zero extra package installs.
- Update the `Makefile` runner command to invoke the chosen script cleanly on Windows, macOS, and Linux.
