"""Fails when a repository's caller of the organisation's Tracking workflow differs from the one every repository uses.

Every repository with issues calls oktoplus-ai/.github's reusable tracking.yml from a workflow of its own
(docs/tracking.md, "A new repository"). Those callers drift one at a time: marketing and agents once had no
workflow_dispatch, so nobody could run the check by hand there, and no caller passed the tracking app's key, so the
called job read an empty secret. This check holds every caller to the same shape. It runs from the root of the
repository it checks, from the agents release's vendor/agents/org-checks/, in the organisation's pull request checks
and in every Tracking run.

    python3 vendor/agents/org-checks/tracking_caller.py oktoplus-ai/marketing   # from the repository root

A caller is any workflow in .github/workflows whose job uses the reusable tracking.yml. Each must

- start on the issue events in ISSUE_TYPES and on workflow_dispatch, with no inputs, and on nothing else, except
  platform, which also runs once a day on a schedule and is the only repository that does;
- pass the key by name, `TRACKING_APP_PRIVATE_KEY: ${{ secrets.TRACKING_APP_PRIVATE_KEY }}`, and never
  `secrets: inherit`. GitHub resolves an environment secret in a called workflow only when the caller passes it, and
  it resolves to an empty string otherwise, with no error (GitHub's "Reuse workflows", "Using inputs and secrets in
  a reusable workflow").

The parser reads only the two blocks it checks, by indentation. It needs nothing beyond the standard library, so it
runs on any runner with `python3 -I`. Exit 1 with one `::error` line per problem.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from annotations import error as annotate
from annotations import plain

REUSABLE = "oktoplus-ai/.github/.github/workflows/tracking.yml@"
DAILY_REPO = "oktoplus-ai/platform"
ISSUE_TYPES = ["opened", "edited", "closed", "reopened", "labeled", "unlabeled", "typed", "untyped", "transferred"]
SECRET = "TRACKING_APP_PRIVATE_KEY"
SECRET_LINE = f"{SECRET}: ${{{{ secrets.{SECRET} }}}}"


def _strip(line: str) -> str:
    """The line without a trailing comment. Workflow lines here hold no `#` inside quotes."""
    return re.sub(r"\s+#.*$", "", line.rstrip()) if not line.lstrip().startswith("#") else ""


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _children(lines: list[str], start: int, parent_indent: int) -> dict[str, list[str]]:
    """The keys directly under the key at lines[start - 1], each with its stripped body lines."""
    out: dict[str, list[str]] = {}
    key = None
    child_indent = None
    for raw in lines[start:]:
        line = _strip(raw)
        if not line.strip():
            continue
        ind = _indent(line)
        if ind <= parent_indent:
            break
        if child_indent is None:
            child_indent = ind
        if ind == child_indent:
            key, _, rest = line.strip().partition(":")
            out[key] = [rest.strip()] if rest.strip() else []
        elif key is not None:
            out[key].append(line.strip())
    return out


def _top_level(lines: list[str], name: str) -> int | None:
    """The index of the line after a top-level key, or None."""
    for i, raw in enumerate(lines):
        line = _strip(raw)
        if _indent(line) == 0 and re.fullmatch(rf'["\']?{name}["\']?:\s*', line):
            return i + 1
    return None


def _types(body: list[str]) -> list[str] | None:
    """The `types` of an `issues` trigger, in flow or block form."""
    text = " ".join(body)
    flow = re.fullmatch(r"types:\s*\[([^\]]*)\]", text)
    if flow:
        return [t.strip().strip("'\"") for t in flow.group(1).split(",") if t.strip()]
    if body and body[0] == "types:":
        return [b[1:].strip().strip("'\"") for b in body[1:] if b.startswith("-")]
    return None


def problems(text: str, repo: str) -> list[str]:
    """What is wrong with one caller workflow's text, for the repository that holds it."""
    lines = text.splitlines()
    found: list[str] = []

    start = _top_level(lines, "on")
    triggers = _children(lines, start, 0) if start is not None else {}
    want = {"issues", "workflow_dispatch"} | ({"schedule"} if repo == DAILY_REPO else set())
    missing, extra = sorted(want - triggers.keys()), sorted(triggers.keys() - want)
    if missing:
        found.append(f"add the trigger(s) {', '.join(missing)}")
    if extra:
        only = " (only platform runs on a schedule)" if "schedule" in extra else ""
        found.append(f"remove the trigger(s) {', '.join(extra)}{only}")
    if "issues" in triggers and _types(triggers["issues"]) != ISSUE_TYPES:
        found.append(f"start on the issue types [{', '.join(ISSUE_TYPES)}], in that order")
    if triggers.get("workflow_dispatch"):
        found.append("give workflow_dispatch no inputs, so a run by hand is the same run as any other")

    jobs_start = _top_level(lines, "jobs")
    jobs = _children(lines, jobs_start, 0) if jobs_start is not None else {}
    callers = {name: body for name, body in jobs.items() if any(b.startswith(f"uses: {REUSABLE}") for b in body)}
    if not callers:
        found.append(f"call {REUSABLE}<commit> from a job")
    for name, body in callers.items():
        if any(re.fullmatch(r"secrets:\s*inherit", b) for b in body):
            found.append(f"job {name}: pass only the key, never `secrets: inherit`")
        elif "secrets:" not in body or SECRET_LINE not in body:
            found.append(f"job {name}: pass the key by name, `secrets:` then `{SECRET_LINE}`")
    return found


def calls_tracking(text: str) -> bool:
    """Whether a workflow's lines, comments left out, name the reusable Tracking workflow, in any case (GitHub's
    owner and repository names ignore case). A comment that shows the caller's shape, as .github's own tracking.yml
    does, calls nothing. Lenient on purpose: problems() holds whatever this finds to the exact shape."""
    return any(REUSABLE.lower() in _strip(line).lower() for line in text.splitlines())


def callers(root: Path) -> tuple[list[Path], list[str]]:
    """Every workflow of the repository at root that calls the reusable Tracking workflow, and what is refused
    outright: a workflows folder outside the checkout, or a symlinked workflow, either of which could point anywhere on
    the runner."""
    folder = root / ".github" / "workflows"
    if not folder.is_dir():
        return [], []
    base = root.resolve()
    if folder.resolve() != base / ".github" / "workflows":
        return [], [".github/workflows: a symlink, which no check follows. Make it a folder of the repository"]
    found, refused = [], []
    for path in sorted([*folder.glob("*.yml"), *folder.glob("*.yaml")]):
        if path.is_symlink():
            refused.append(f"{path.relative_to(root)}: a symlink, which no check follows. Make it a file")
            continue
        if calls_tracking(path.read_text(encoding="utf-8")):
            found.append(path)
    return found, refused


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: tracking_caller.py <owner/repository>", file=sys.stderr)
        return 2
    repo = args[0]
    root = Path.cwd()
    paths, refused = callers(root)
    for reason in refused:
        print(annotate(reason))
    if refused:
        return 1
    if not paths:
        print(plain(f"{repo} has no Tracking caller, so there is nothing to hold to the shape."))
        return 0
    failed = False
    for path in paths:
        rel = path.relative_to(root)
        for problem in problems(path.read_text(encoding="utf-8"), repo):
            failed = True
            print(annotate(f"The Tracking caller must match every other repository's: {problem}.", file=str(rel)))
    if not failed:
        names = ", ".join(str(p.relative_to(root)) for p in paths)
        print(plain(f"{names}: the same triggers and key as every Tracking caller."))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
