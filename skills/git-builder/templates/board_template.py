#!/usr/bin/env python3
"""Lean backend template for a repo-tailored issuectl Board + /questions app.

Copy to scripts/issues/board.py (or translate this contract to the repo's
preferred language) and replace PAGE_BOARD and PAGE_QUESTIONS with a visual UI
tailored to the repository's development cycle (see references/board-guide.md).

Commands:
  serve [--host H] [--port N]   live board (/) and question-answering deck (/questions)
  html                          static snapshot in the OS temp folder

Env: BOARD_HOST, BOARD_PORT, NO_BROWSER=1, ISSUECTL=/path/to/issuectl
"""

from __future__ import annotations

import argparse
import http.server
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO_NAME = ROOT.name
DEFAULT_PORT = int(os.environ.get("BOARD_PORT", "7878"))

# Fallback transition graph when .issuectl/transitions.yaml is absent.
DEFAULT_STATUS_RULES: dict[str, list[str]] = {
    "untriaged": ["needs-info", "fixed", "done", "wontfix", "duplicate", "cannot-reproduce", "obsolete"],
    "needs-info": ["untriaged", "deferred", "open"],
    "deferred": ["untriaged", "needs-info", "open"],
    "in-progress": ["open", "testing"],
    "testing": ["in-progress"],
    "fixed": ["open", "in-progress", "testing"],
    "done": ["open", "in-progress", "testing"],
    "wontfix": ["untriaged", "needs-info", "deferred", "open", "in-progress", "testing"],
    "duplicate": ["untriaged", "needs-info", "deferred", "open"],
    "cannot-reproduce": ["untriaged", "needs-info", "deferred", "open"],
    "obsolete": ["untriaged", "needs-info", "deferred", "open"],
}

CLOSING_STATUSES = {"done", "fixed", "wontfix", "duplicate", "cannot-reproduce", "obsolete"}


class IssuectlError(Exception):
    pass


def find_issuectl() -> str:
    exe = os.environ.get("ISSUECTL") or shutil.which("issuectl")
    if not exe:
        raise IssuectlError(
            "issuectl is not on PATH. Install it: brew install jarimustonen/issuectl/issuectl "
            "(or: cargo install issuectl)."
        )
    return exe


def owner_slug() -> str:
    """Slugified git user.name used as the issuectl note author."""
    who = subprocess.run(
        ["git", "config", "user.name"], cwd=ROOT, capture_output=True, text=True
    ).stdout.strip()
    return "-".join(who.lower().split()) or "owner"


def load_issues() -> list[dict]:
    """Load all issues (open + closed) with bodies from `issuectl --json ls --all`."""
    exe = find_issuectl()
    r = subprocess.run(
        [exe, "--json", "ls", "--all"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if r.returncode:
        raise IssuectlError(f"issuectl ls: {(r.stderr or r.stdout).strip()[-500:]}")
    try:
        data = json.loads(r.stdout)["data"]
    except (ValueError, KeyError) as exc:
        raise IssuectlError(f"Unexpected issuectl JSON output: {exc}") from exc

    out = []
    for i in data:
        extra = i.get("extra") or {}
        out.append(
            {
                "slug": i["slug"],
                "title": i.get("title") or i["slug"],
                "type": i.get("type") or "",
                "status": i.get("status") or "",
                "priority": i.get("priority") or "normal",
                "epic": i.get("epic") or "",
                "parent": extra.get("parent") or "",
                "labels": i.get("labels") or [],
                "blockedBy": [b.lstrip("@") for b in i.get("blocked_by") or []],
                "related": [b.lstrip("@") for b in i.get("related") or []],
                "assignee": i.get("assignee") or "",
                "created": i.get("created") or "",
                "updated": i.get("updated") or "",
                "closed": i.get("closed") or "",
                "body": i.get("body") or "",
            }
        )
    return out


def parse_grilling_questions(body: str, author: str) -> dict:
    """Reference parser for the /questions deck (also mirrorable in client JS).

    Slices the body after the latest comment by `@<author>`, counts open `❓`
    items, and splits each item on `➡️` into `{question, proposed}`.
    """
    text = body or ""
    last_end = -1
    for m in re.finditer(rf"(?:^|\n)###[^\n]*@{re.escape(author)}[^\n]*", text):
        last_end = m.end()
    pending = text[last_end:] if last_end >= 0 else text

    parts = pending.split("❓")
    questions = []
    for seg in parts[1:]:
        halves = seg.split("➡", 1)
        q = re.sub(r"\n?-{3,}\s*$", "", halves[0]).replace("**", "").strip()
        proposed = ""
        if len(halves) > 1:
            proposed = re.split(r"\n-{3,}|\n####|\n###\s", halves[1])[0]
            proposed = proposed.replace("\ufe0f", "").replace("**", "").strip()
        if q:
            questions.append({"q": q, "proposed": proposed})

    answered = (not questions) or bool(
        re.search(r"(?:^|\n)(?:Answered\b|##\s*Decided\b)", pending)
    )
    return {"questions": questions, "answered": answered}


def signature() -> tuple[int, float]:
    n, newest = 0, 0.0
    issues_dir = ROOT / "issues"
    if issues_dir.is_dir():
        for p in issues_dir.glob("**/item.md"):
            n += 1
            try:
                newest = max(newest, p.stat().st_mtime)
            except OSError:
                pass
    return n, newest


def validate_slug(slug: str) -> Path:
    if not slug or "/" in slug or "\\" in slug or ".." in slug:
        raise IssuectlError(f"Invalid slug: {slug}")
    issue_dir = ROOT / "issues" / slug
    if not issue_dir.is_dir():
        raise IssuectlError(f"Issue directory not found: {issue_dir}")
    return issue_dir


def get_issue_info(slug: str) -> tuple[str, str]:
    item_path = validate_slug(slug) / "item.md"
    if not item_path.is_file():
        raise IssuectlError(f"Issue file not found: {item_path}")
    status, itype = "open", "task"
    text = item_path.read_text(encoding="utf-8", errors="replace")
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            for line in parts[1].splitlines():
                s = line.strip()
                if s.startswith("status:"):
                    status = s.split(":", 1)[1].strip()
                elif s.startswith("type:"):
                    itype = s.split(":", 1)[1].strip()
    return status, itype


def load_transition_rules() -> dict[str, list[str]]:
    rules = dict(DEFAULT_STATUS_RULES)
    p = ROOT / ".issuectl" / "transitions.yaml"
    if p.is_file():
        curr_status = None
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            s = line.strip()
            if not s or s.startswith("#") or s.startswith("version:") or s.startswith("status_rules:"):
                continue
            if s.endswith(":"):
                curr_status = s[:-1].strip()
            elif curr_status and "allowed_from:" in s:
                val = s.split("allowed_from:", 1)[1].strip()
                if val.startswith("[") and val.endswith("]"):
                    rules[curr_status] = [x.strip() for x in val[1:-1].split(",") if x.strip()]
    return rules


def find_transition_path(
    src: str, dst: str, rules: dict[str, list[str]], itype: str = "task"
) -> list[str] | None:
    if src == dst:
        return [src]
    invalid = {"done"} if itype == "bug" else {"fixed", "cannot-reproduce"}
    all_statuses = (set(rules.keys()) | {src, dst, "open"}) - invalid
    for srcs in rules.values():
        all_statuses.update(s for s in srcs if s not in invalid)
    all_statuses |= {src, dst}

    graph: dict[str, set[str]] = {s: set() for s in all_statuses}
    for dest_s, allowed_srcs in rules.items():
        if dest_s in invalid and dest_s != dst:
            continue
        for s in allowed_srcs:
            if s in invalid and s != src:
                continue
            if s in graph:
                graph[s].add(dest_s)
    for s in all_statuses:
        if s != "open" and "open" in graph:
            graph[s].add("open")

    queue = [[src]]
    visited = {src}
    while queue:
        path = queue.pop(0)
        curr = path[-1]
        neighbors = list(graph.get(curr, []))
        if dst not in CLOSING_STATUSES:
            neighbors.sort(key=lambda n: (1 if n in CLOSING_STATUSES else 0, n))
        for nxt in neighbors:
            if nxt == dst:
                return path + [nxt]
            if nxt not in visited:
                visited.add(nxt)
                queue.append(path + [nxt])
    return None


def move_issue(slug: str, new_status: str) -> None:
    validate_slug(slug)
    exe = find_issuectl()
    curr_status, itype = get_issue_info(slug)

    if itype == "bug":
        if new_status == "done":
            new_status = "fixed"
    else:
        if new_status == "fixed":
            new_status = "done"
        elif new_status == "cannot-reproduce":
            new_status = "wontfix"

    if curr_status == new_status:
        return

    r = subprocess.run(
        [exe, "update", slug, "--status", new_status],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if r.returncode == 0:
        return

    path = find_transition_path(curr_status, new_status, load_transition_rules(), itype)
    if not path or len(path) <= 1:
        raise IssuectlError(f"issuectl update: {(r.stderr or r.stdout).strip()[-500:]}")
    for step in path[1:]:
        r = subprocess.run(
            [exe, "update", slug, "--status", step],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if r.returncode != 0:
            raise IssuectlError(f"issuectl update to {step}: {(r.stderr or r.stdout).strip()[-500:]}")


def add_comment(slug: str, text: str) -> None:
    validate_slug(slug)
    if not text.strip():
        raise IssuectlError("The comment is empty.")
    exe = find_issuectl()
    r = subprocess.run(
        [exe, "note", slug, "--as", owner_slug(), "--stdin"],
        cwd=ROOT,
        input=text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if r.returncode != 0:
        raise IssuectlError(f"issuectl note: {(r.stderr or r.stdout).strip()[-500:]}")


def delete_issue(slug: str) -> None:
    issue_dir = validate_slug(slug)
    exe = find_issuectl()
    for item in load_issues():
        other = item["slug"]
        if other == slug:
            continue
        if slug in item.get("blockedBy", []):
            subprocess.run([exe, "update", other, "--remove-blocked-by", slug], cwd=ROOT, capture_output=True)
        if slug in item.get("related", []):
            subprocess.run([exe, "update", other, "--remove-related", slug], cwd=ROOT, capture_output=True)
        if item.get("epic") == slug:
            subprocess.run([exe, "update", other, "--no-epic"], cwd=ROOT, capture_output=True)
        if item.get("parent") == slug:
            subprocess.run([exe, "update", other, "--clear-field", "parent"], cwd=ROOT, capture_output=True)
    shutil.rmtree(issue_dir)


# Replace these minimal placeholders with a custom visual board and /questions UI
# tailored to the repository's dev cycle (see references/board-guide.md).
PAGE_BOARD = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__REPO__ board</title></head><body>
<h1>__REPO__ board</h1><p><a href="/questions">Questions &rarr;</a></p>
<pre id="out"></pre>
<script id="seed" type="application/json">__SEED__</script>
<script>
const data = JSON.parse(document.getElementById('seed').textContent);
document.getElementById('out').textContent = JSON.stringify(data, null, 2);
</script></body></html>
"""

PAGE_QUESTIONS = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__REPO__ questions</title></head><body>
<h1>__REPO__ questions</h1><p><a href="/">&larr; Board</a></p>
<pre id="out"></pre>
<script id="seed" type="application/json">__SEED__</script>
<script>
const ME = "__ME__";
const data = JSON.parse(document.getElementById('seed').textContent);
document.getElementById('out').textContent = 'Author: ' + ME + '\\n' + JSON.stringify(data.issues.filter(i => (i.body||'').includes('❓')), null, 2);
</script></body></html>
"""


class Cache:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.stamp: tuple[int, float] | None = None
        self.payload: dict = {"error": "Reading issues...", "issues": [], "generated": "", "stamp": ""}

    def invalidate(self) -> None:
        with self.lock:
            self.stamp = None

    def refresh(self) -> dict:
        sig = signature()
        with self.lock:
            if sig == self.stamp and not self.payload.get("error"):
                return self.payload
            try:
                self.payload = {
                    "issues": load_issues(),
                    "generated": time.strftime("%a %H:%M:%S"),
                    "stamp": f"{sig[0]}:{sig[1]}",
                }
                self.stamp = sig
            except IssuectlError as exc:
                self.payload = {"error": str(exc), "issues": [], "generated": "", "stamp": "error"}
            return self.payload


def render_board(payload: dict) -> str:
    seed = json.dumps(payload).replace("</", "<\\/")
    return PAGE_BOARD.replace("__REPO__", REPO_NAME).replace("__SEED__", seed)


def render_questions(payload: dict) -> str:
    seed = json.dumps(payload).replace("</", "<\\/")
    return (
        PAGE_QUESTIONS.replace("__REPO__", REPO_NAME)
        .replace("__SEED__", seed)
        .replace("__ME__", owner_slug())
    )


def lan_ip() -> str:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def serve(host: str, port: int) -> int:
    cache = Cache()
    first = cache.refresh()
    if first.get("error"):
        print(first["error"], file=sys.stderr)
        return 1

    class Handler(http.server.BaseHTTPRequestHandler):
        def _send(self, code: int, ctype: str, body: bytes) -> None:
            try:
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)
            except ConnectionError:
                pass

        def do_GET(self) -> None:  # noqa: N802
            path = self.path.split("?")[0]
            if path == "/api/issues":
                self._send(200, "application/json", json.dumps(cache.refresh()).encode())
            elif path == "/":
                self._send(200, "text/html; charset=utf-8", render_board(cache.refresh()).encode())
            elif path == "/questions":
                self._send(200, "text/html; charset=utf-8", render_questions(cache.refresh()).encode())
            else:
                self._send(204, "text/plain", b"")

        def do_POST(self) -> None:  # noqa: N802
            path = self.path.split("?")[0]
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length) if length > 0 else b""
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
            except Exception as exc:
                self._send(400, "application/json", json.dumps({"error": f"Invalid JSON: {exc}"}).encode())
                return

            try:
                if path == "/api/issue/move":
                    slug, status = body.get("slug"), body.get("status")
                    if not slug or not status:
                        raise IssuectlError("Missing slug or status")
                    move_issue(slug, status)
                    cache.invalidate()
                    self._send(200, "application/json", json.dumps({"ok": True, "slug": slug, "status": status}).encode())
                elif path == "/api/issue/comment":
                    slug = body.get("slug") or ""
                    add_comment(slug, str(body.get("text") or ""))
                    cache.invalidate()
                    self._send(200, "application/json", json.dumps({"ok": True, "slug": slug}).encode())
                elif path == "/api/issue/delete":
                    slug = body.get("slug") or ""
                    delete_issue(slug)
                    cache.invalidate()
                    self._send(200, "application/json", json.dumps({"ok": True, "slug": slug}).encode())
                else:
                    self._send(404, "application/json", json.dumps({"error": "Not found"}).encode())
            except IssuectlError as exc:
                self._send(400, "application/json", json.dumps({"error": str(exc)}).encode())
            except Exception as exc:
                self._send(500, "application/json", json.dumps({"error": f"Server error: {exc}"}).encode())

        def log_message(self, *args) -> None:
            pass

    try:
        server = http.server.ThreadingHTTPServer((host, port), Handler)
    except OSError:
        print(
            f"Port {port} is busy: pick another with BOARD_PORT=<n>.",
            file=sys.stderr,
        )
        return 1

    server.daemon_threads = True
    local = host in ("0.0.0.0", "::")
    url = f"http://127.0.0.1:{port}" if local else f"http://{host}:{port}"
    print(f"{REPO_NAME} board live at {url} ({len(first['issues'])} issues; Ctrl+C stops).", flush=True)
    if local or host not in ("127.0.0.1", "localhost", "::1"):
        print(f"LAN: http://{lan_ip() if local else host}:{port}", flush=True)
    if not os.environ.get("NO_BROWSER"):
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=f"Board and /questions server for {REPO_NAME}.")
    ap.add_argument("command", nargs="?", default="serve", choices=("serve", "html"))
    ap.add_argument("--host", default=os.environ.get("BOARD_HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = ap.parse_args()

    if args.command == "serve":
        return serve(args.host, args.port)

    payload = Cache().refresh()
    if payload.get("error"):
        print(payload["error"], file=sys.stderr)
        return 1
    out = Path(tempfile.gettempdir()) / f"{REPO_NAME.lower()}-board.html"
    out.write_text(render_board(payload), encoding="utf-8")
    print(f"Wrote {out}")
    if not os.environ.get("NO_BROWSER"):
        webbrowser.open(out.as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
