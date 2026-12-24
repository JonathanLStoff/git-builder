# `rel-*` GitHub Actions Build & Release Guide

Tailor `.github/workflows/release.yml` to the repository's **application type, target platforms, and distribution channels** discovered in Phase 1. Start from [release.yml.tmpl](../templates/release.yml.tmpl) rather than shipping generic unused jobs.

---

## Trigger Convention

| Event | What Runs |
| --- | --- |
| `push` to `main` (or `pull_request`) | Fast CI checks only (compile/type-check, lint, unit tests if present). Never publishes artifacts. |
| `push` to branch `rel-*` or tag `rel-*` | Full staged build & release pipeline (`ci` → platform/target `build-*` jobs → `release` + optional publish stages). |
| `workflow_dispatch` (`stage: all \| <job>`) | Runs the full pipeline (`all`) or executes a single named stage standalone for fast retries without re-running upstream stages. |

Use `startsWith(github.ref_name, 'rel-')` so the same workflow supports both `rel-*` release branches (e.g. `rel-1.2.0`) and `rel-*` tags. Exclude `dependabot/**` branches from push triggers.

---

## Tailoring by Application Type

Match the `build-*` and `release` jobs to what the user is actually building:

| Application Type | Typical `ci` Job | Typical `build-*` Jobs (on `rel-*`) | Release Output |
| --- | --- | --- | --- |
| **CLI / Native Binary** *(Rust, Go, C/C++)* | `cargo check` / `go vet` / lint | Matrix across `ubuntu-latest`, `macos-latest`, `windows-latest`; package archives + `SHA256SUMS.txt` | GitHub Release assets + checksums |
| **Desktop / Mobile App** *(Tauri, Electron, Flutter)* | Backend + frontend compile/type-check | Parallel desktop builds (`build-linux`, `build-macos`, `build-windows`); optional mobile (`build-android`, `build-ios`) sequenced per host if self-hosted | GitHub Release installers (`.dmg`, `.exe`/`.msi`, `.AppImage`/`.deb`/`.rpm`, `.apk`/`.aab`) + optional store/package-manager publish |
| **Web App / Site** *(Vite, Next.js, Astro)* | Type-check + lint + production build dry run | Production bundle + optional static archive | GitHub Release bundle and/or deploy step (GitHub Pages, Cloudflare, Vercel) |
| **Library / Package** *(npm, PyPI, Cargo)* | Build + type-check + lint | Build wheel/sdist or pack tarball / crate dry-run | GitHub Release + optional registry publish (trusted publishing / OIDC preferred) |
| **Firmware / Hardware** *(ESP32, Arduino, Embedded)* | Compile check against target FQBN / board | Compile release (+ optional debug) `.bin`/`.elf` images + companion app if present | GitHub Release firmware binaries |

---

## Runner & Security Conventions

1. **Runners**: Default to GitHub-hosted runners (`ubuntu-latest`, `macos-latest`, `windows-latest`). Switch to `self-hosted` labels (e.g. `[self-hosted, macOS, ARM64]`) only when the user explicitly confirms they run self-hosted hardware/signing runners.
2. **Permissions**: Set minimal top-level `permissions: { contents: read }` and elevate `contents: write` only on the `release` job (or top-level if multiple jobs create/upload releases).
3. **Concurrency**: Group by `ci-release-${{ github.ref }}`; set `cancel-in-progress: true` for CI branches, and avoid cancelling an in-flight `rel-*` publish (`cancel-in-progress: ${{ !startsWith(github.ref_name, 'rel-') }}`).
4. **Release notes & tags**: When triggered by a `rel-*` branch (not a tag), derive the version from the project manifest (`Cargo.toml`, `package.json`, `pyproject.toml`, etc.) or strip the `rel-` prefix (`v${VERSION}`) before creating/updating the GitHub Release via `gh release`.
5. **Secrets checklist**: Never hardcode tokens or signing passphrases. Document any required GitHub Actions secrets/environments (`prod`, signing keys, store tokens) at the top of `.github/workflows/release.yml` as comments.
