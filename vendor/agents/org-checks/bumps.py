#!/usr/bin/env python3
"""Keeps the release app's open bump pull requests current, so each one merges itself.

    python3 -I bumps.py keep-current --app-slug oktoplus-releases --repository oktoplus-ai/platform

Each bump pull request has GitHub's auto-merge on (release.yml), and it merges once every required check is green on
an up-to-date branch. When the repository's default branch moves first, the bump is behind and auto-merge waits. This
brings such a bump up to date, as Renovate does for its own pull requests, and GitHub keeps auto-merge on across the
update. It updates a bump that is behind with auto-merge on, whatever its checks say: on a behind branch no run can lead
to a merge, because the ruleset wants the branch up to date, so nothing useful is cancelled; and a red bump gets the
default branch's fixes and runs again. One that stays red is a person's to fix (the fix-red-ci skill). It reads no
check (the app has no Checks permission), only what the pull request says about itself.

Every repository runs it on each push to its default branch, the moment a bump can fall behind, and once a day as a
safety net, through the organisation's reusable Bumps workflow (oktoplus-ai/.github's bumps.yml), which checks it out
from the copy .github carries. Asks GitHub through the gh CLI with GH_TOKEN, the release app's token for that one
repository. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from collections.abc import Callable

FIELDS = "number,headRefName,author,mergeStateStatus,autoMergeRequest,url"
# GitHub works a pull request's merge state out when someone asks, so the first answer is often UNKNOWN.
UNKNOWN_RETRIES = 4
UNKNOWN_WAIT_SECONDS = 5

Gh = Callable[[list[str]], str]


def why_not(pr: dict, app_slug: str) -> str:
    """Why this pull request is left alone, or "" when it is a bump to bring up to date."""
    author = (pr.get("author") or {}).get("login") or ""
    if author not in {f"app/{app_slug}", f"{app_slug}[bot]"} or not str(pr.get("headRefName") or "").startswith(
        "agents/v"
    ):
        return "not a release bump"
    if not pr.get("autoMergeRequest"):
        return "auto-merge is off"
    if pr.get("mergeStateStatus") != "BEHIND":
        return f"not behind ({pr.get('mergeStateStatus')})"
    return ""


def settled(gh: Gh, repo: str, pr: dict, sleep: Callable[[float], None]) -> dict:
    """pr, with its merge state asked again while GitHub still answers UNKNOWN."""
    for _ in range(UNKNOWN_RETRIES):
        if pr.get("mergeStateStatus") != "UNKNOWN":
            break
        sleep(UNKNOWN_WAIT_SECONDS)
        state = json.loads(gh(["pr", "view", str(pr["number"]), "--repo", repo, "--json", "mergeStateStatus"]) or "{}")
        pr = {**pr, "mergeStateStatus": state.get("mergeStateStatus")}
    return pr


def keep_current(
    gh: Gh, repositories: list[str], app_slug: str, sleep: Callable[[float], None] = time.sleep
) -> list[str]:
    """Updates every bump that needs it and returns one line per bump looked at."""
    lines = []
    for repo in repositories:
        found = json.loads(
            gh(["pr", "list", "--repo", repo, "--state", "open", "--author", f"app/{app_slug}", "--json", FIELDS])
            or "[]"
        )
        for pr in found:
            pr = settled(gh, repo, pr, sleep)
            reason = why_not(pr, app_slug)
            if reason:
                lines.append(f"{repo}#{pr['number']}: left alone, {reason}.")
                continue
            gh(["pr", "update-branch", str(pr["number"]), "--repo", repo])
            lines.append(f"{repo}#{pr['number']}: brought up to date; auto-merge stays on.")
    return lines


def gh_cli(args: list[str]) -> str:
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"gh {' '.join(args[:2])} failed: {r.stderr.strip()[:400]}")
    return r.stdout


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["keep-current"])
    parser.add_argument("--app-slug", required=True)
    parser.add_argument("--repository", action="append", required=True, help="owner/name; repeat for more than one")
    args = parser.parse_args(argv)
    for line in keep_current(gh_cli, args.repository, args.app_slug) or ["No open bump pull request."]:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
