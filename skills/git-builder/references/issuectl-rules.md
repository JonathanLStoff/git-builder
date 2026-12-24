# `issuectl` Schema & Transition Reference

Use this reference when customizing `issues/.schema.yaml` and `.issuectl/transitions.yaml` after `issuectl init` to match the repo's development cycle.

## Standard Files Created by `issuectl init`

- `issues/.schema.yaml` — declares required fields, allowed enums (`type`, `status`, `priority`), `status_classes` (`active` vs `closing`), `dod`, and `status_aliases` / `type_aliases`.
- `issues/AGENTS.md` — directory-level documentation explaining `issuectl` locking and skills.
- `.issuectl/transitions.yaml` — whitelist (`allowed_from`) and optional preconditions (`requires_assignee`, `requires_commits`, `requires_acceptance_criteria_checked`).
- `.issuectl/AGENTS.md` — durable tracker policy + auto-generated schema summary (`issuectl doctor --fix` refreshes the managed block).

## Recommended Baseline Workflow

Default statuses (proven across `SharkOS` and `OrbitX`):
- **Active**: `open`, `in-progress`, `testing`, `untriaged`, `needs-info`, `deferred`
- **Closing**: `done` (non-bugs), `fixed` (bugs), `wontfix`, `duplicate`, `cannot-reproduce`, `obsolete`

Default transition flow in `.issuectl/transitions.yaml`:
- `in-progress`: `allowed_from: [open, testing]`
- `testing`: `allowed_from: [in-progress]`
- `done` / `fixed`: `allowed_from: [open, in-progress, testing]`
- `untriaged`: `allowed_from: [needs-info, fixed, done, wontfix, duplicate, cannot-reproduce, obsolete]`
- `needs-info`: `allowed_from: [untriaged, deferred, open]`
- `deferred`: `allowed_from: [untriaged, needs-info, open]`
- `wontfix`: `allowed_from: [untriaged, needs-info, deferred, open, in-progress, testing]`
- `duplicate` / `cannot-reproduce` / `obsolete`: `allowed_from: [untriaged, needs-info, deferred, open]`

## Customizing for the Repo's Dev Cycle

When the user chooses custom workflow stages in Phase 1:

1. Add any custom statuses to `fields.status.enum` in `issues/.schema.yaml`.
2. Classify every non-built-in status under `status_classes:` (`active` or `closing`) in `issues/.schema.yaml` so `issuectl doctor` and `closed:` date enforcement understand it.
3. Add matching `allowed_from:` rules in `.issuectl/transitions.yaml`.
4. If the repo uses epics > stories > work items (like `OrbitX`), ensure `fields.type.enum` includes `[bug, task, feature, improvement, chore, epic, story, decision, spike]` and declare optional `parent:` field.
5. Run `issuectl doctor --fix` (or `issuectl doctor`) after editing so `.issuectl/AGENTS.md` regenerates its schema-derived block and confirms zero schema errors.

## Mutation Hygiene (Always Enforce)

- Never hand-edit YAML frontmatter in `issues/*/item.md` and never `mv` an issue directory.
- Always mutate frontmatter via `issuectl create`, `issuectl update`, `issuectl set`, `issuectl close`, `issuectl depend`, `issuectl note`, and `issuectl rename`.
- Editing the markdown body below the closing `---` is allowed (and enforced by `.agents/hooks/issuectl_guard.py`).
- Pass `--json` in scripts (`issuectl --json ls --all` reads records from `.data`).
