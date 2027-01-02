#!/usr/bin/env python3
"""SessionStart hook: a short orientation that Claude Code adds to the session's context, in any OktoPlus repository.

Kept short on purpose. The repository's CLAUDE.md, which every session loads, holds its rules; the skills load on
demand. This adds what those cannot: which repository this is, where the work stands today (read from the
repository's docs/now.md when it has one), how the team ships, and a warning when the plugin runs from another
checkout than the session's. The oktoplus-platform plugin adds platform's own lines.

Standard library only, Python 3.9 or later. Reads the hook payload as JSON on stdin for the session's folder.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

MAX_ORDER_LINES = 12


def session_folder() -> Path:
    """The session's folder: the payload's cwd, else the project folder Claude Code names, else where we run."""
    try:
        payload = json.loads(sys.stdin.read() or "{}") if not sys.stdin.isatty() else {}
    except ValueError:
        payload = {}
    cwd = payload.get("cwd") if isinstance(payload, dict) else None
    return Path(cwd or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())


def checkout_of(folder: Path) -> Path | None:
    try:
        r = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=folder, capture_output=True, text=True,
                           timeout=3)
    except (OSError, subprocess.SubprocessError):
        return None
    return Path(r.stdout.strip()).resolve() if r.returncode == 0 and r.stdout.strip() else None


def repository_name(root: Path) -> str:
    try:
        r = subprocess.run(["git", "remote", "get-url", "origin"], cwd=root, capture_output=True, text=True,
                           timeout=3)
    except (OSError, subprocess.SubprocessError):
        return root.name
    found = re.search(r"[/:]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", r.stdout.strip()) if r.returncode == 0 else None
    return found.group(1) if found else root.name


def current_order(root: Path) -> list[str]:
    """The ranked rows of the table under "## The order" in docs/now.md (rank, epic, what it gives), or its
    numbered list, one line per item, links shortened."""
    try:
        text = (root / "docs" / "now.md").read_text(encoding="utf-8")
    except OSError:
        return []
    section = re.search(r"^## The order\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not section:
        return []
    items = []
    for line in section.group(1).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.lstrip().startswith("|") else []
        if cells and re.match(r"^\d", cells[0]):
            items.append(" ".join([cells[0] + "."] + cells[1:]))
        elif re.match(r"^\d+\.\s", line):
            items.append(line.strip())
    short = []
    for item in items[:MAX_ORDER_LINES]:
        item = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", item)
        short.append(item if len(item) <= 160 else item[:157] + "...")
    return short


def loaded_elsewhere(root: Path | None) -> str:
    """The checkout this plugin runs from, when it is not the session's. Claude Code remembers a directory
    marketplace by the first checkout that registered it, so a second clone or a worktree runs the first one's
    build of the plugin, which may be another version."""
    plugin_checkout = checkout_of(Path(__file__).resolve().parent)
    if not plugin_checkout or not root or plugin_checkout == root:
        return ""
    if not (plugin_checkout / ".claude" / "settings.json").is_file():
        return ""  # the plugin lives outside any consumer checkout (an install cache, the agents repository)
    return str(plugin_checkout)


def main() -> None:
    folder = session_folder()
    root = checkout_of(folder)
    name = repository_name(root) if root else folder.name
    version = (Path(__file__).resolve().parents[1] / "VERSION")
    tag = version.read_text().strip() if version.is_file() else "unreleased"
    print(f"OktoPlus team context (oktoplus plugin {tag}, oktoplus-ai/agents), in {name}:")
    elsewhere = loaded_elsewhere(root)
    if elsewhere:
        print(f"- Warning: the oktoplus plugin runs from {elsewhere}, not from this checkout ({root}). Its skills, "
              "agents and guard are that checkout's build. Open Claude Code from this checkout's main folder, or "
              "run `/plugin marketplace update oktoplus`.")
    order = current_order(root) if root else []
    if order:
        print("- Where the work stands (docs/now.md, one build lane at a time, in this order):")
        for item in order:
            print(f"  {item}")
    elif root and (root / "docs" / "now.md").is_file():
        print("- Where the work stands: read docs/now.md.")
    print("- Rules: this repository's CLAUDE.md, and each folder's CLAUDE.md inside it. Verify against the code before "
          "changing or describing anything.")
    print("- Skills for every repository: write-issue for every finding, fix-red-ci, review-pr, handle-incident for an "
          "outage or a leaked secret, write-postmortem, docs-upkeep and ship-pr to finish. New here: onboard-teammate.")
    print("- Before a pull request: security-reviewer for auth, data, secrets or AI, and copy-reviewer for client "
          "text. Merge your own pull request once every check is green (oktoplus:ship-pr). Commits carry your own "
          "git identity and never AI attribution.")
    print(f"- If you cannot push or merge (`gh api repos/{name} --jq .permissions.push` prints anything but true), "
          "stop on a local branch with every check run and committed as yourself, push nothing, ask for access with "
          "the repository's Access request issue form, and say in your report that the work waits on access.")


if __name__ == "__main__":
    main()
