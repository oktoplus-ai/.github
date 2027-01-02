"""Whether a pull request names the issue it works on, as docs/tracking.md requires.

A pull request passes when its description has a line that links an open or closed issue of this repository, or of
another repository of the organisation (the plan spans them, and the two .github repositories file in platform):

    Closes #123        Fixes #123        Refs #123        Refs oktoplus-ai/platform#123

(and the usual variants: close, closed, fix, fixed, resolve, resolves, resolved, ref, with or without a colon). Text
inside HTML comments does not count, so the template's hints never pass on their own. At least one linked number
must be an issue, not a pull request.

Two exemptions, and only these:

1. A pull request an exempt bot opened, Dependabot or the release app, matched by login and user id
   (exempt_bots.py). The dependency or release bump is the whole story.
2. A docs-only typo fix: the description says `No issue: <reason>` and every changed file is Markdown.

    python3 vendor/agents/org-checks/issue_link.py <repo> <pull request number>   # exit 0 passes, 1 not

Standard library only; asks GitHub through the gh CLI with GH_TOKEN (pull-requests and issues read). It reads the
description from the API at run time, so after editing a description, re-run the failed job. Used by the
organisation checks every repository runs (oktoplus-ai/.github's org-pull-request.yml, from the agents release it
carries in vendor/agents/org-checks/); tested in org-checks/tests/test_issue_link.py.
"""

import json
import re
import subprocess
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from annotations import error as annotate
from annotations import plain
from exempt_bots import exempt_bot

COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
KEYWORD = r"(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?|refs?)"
LINK = re.compile(
    rf"\b{KEYWORD}\b:?[ \t]+(?:(?P<repo>[\w.-]+/[\w.-]+)#|#|https://github\.com/(?P<url>[\w.-]+/[\w.-]+)/issues/)"
    r"(?P<number>\d+)\b",
    re.IGNORECASE,
)
NO_ISSUE = re.compile(r"^[ \t]*No issue:[ \t]*(?P<reason>\S.*)$", re.IGNORECASE | re.MULTILINE)

Api = Callable[[str], object]


@dataclass(frozen=True)
class Verdict:
    ok: bool
    reason: str


def linked_numbers(body: str, repo: str) -> list[int]:
    """The issue numbers of this repository that the description links, outside HTML comments, in order."""
    text = COMMENT.sub("", body or "")
    numbers: list[int] = []
    for match in LINK.finditer(text):
        other = match.group("repo") or match.group("url")
        if other and other.lower() != repo.lower():
            continue
        number = int(match.group("number"))
        if number not in numbers:
            numbers.append(number)
    return numbers


def linked_org_issues(body: str, repo: str) -> list[tuple[str, int]]:
    """The issues of another repository of the same owner that the description links (`Refs oktoplus-ai/platform#12`
    or its URL), outside HTML comments, in order. The organisation has one plan across its repositories, and the two
    .github repositories have issues turned off, so their work is filed in platform (docs/tracking.md there)."""
    owner = repo.split("/")[0].lower()
    found: list[tuple[str, int]] = []
    for match in LINK.finditer(COMMENT.sub("", body or "")):
        other = match.group("repo") or match.group("url")
        if not other or other.lower() == repo.lower() or other.split("/")[0].lower() != owner:
            continue
        ref = (other, int(match.group("number")))
        if ref not in found:
            found.append(ref)
    return found


def no_issue_reason(body: str) -> str | None:
    match = NO_ISSUE.search(COMMENT.sub("", body or ""))
    return match.group("reason").strip() if match else None


def decide(
    body: str,
    author: object,
    files: Iterable[str],
    repo: str,
    is_issue: Callable[[int], bool],
    is_org_issue: Callable[[str, int], bool] | None = None,
) -> Verdict:
    """author is the GitHub user who opened the pull request, as the API gives it (login and id). is_org_issue says
    whether another repository of the same owner has that issue; without it only this repository's issues count."""
    bot = exempt_bot(author)
    if bot:
        return Verdict(True, f"{bot.what}: exempt (docs/tracking.md).")
    numbers = linked_numbers(body, repo)
    issues = [n for n in numbers if is_issue(n)]
    if issues:
        return Verdict(True, "Links " + ", ".join(f"#{n}" for n in issues) + ".")
    org_issues = [(r, n) for r, n in linked_org_issues(body, repo) if is_org_issue and is_org_issue(r, n)]
    if org_issues:
        return Verdict(True, "Links " + ", ".join(f"{r}#{n}" for r, n in org_issues) + ".")
    if numbers:
        listed = ", ".join(f"#{n}" for n in numbers)
        return Verdict(False, f"{listed} is not an issue of {repo}. Link the issue this work belongs to.")
    reason = no_issue_reason(body)
    if reason:
        changed = list(files)
        other = [f for f in changed if not f.lower().endswith(".md")]
        if changed and not other:
            return Verdict(True, f"Docs-only change with no issue: {reason}")
        return Verdict(
            False,
            "`No issue:` is only for docs-only typo fixes, and this changes "
            + ", ".join(other[:5])
            + (" and more" if len(other) > 5 else "")
            + ". File an issue under its epic and link it.",
        )
    return Verdict(
        False,
        "The description names no issue. Add a line `Closes #N`, `Fixes #N` or `Refs #N` "
        "(docs/tracking.md), then re-run this job.",
    )


def gh_api(path: str) -> object:
    out = subprocess.run(["gh", "api", path], check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def changed_files(api: Api, repo: str, number: int) -> list[str]:
    files: list[str] = []
    page = 1
    while True:
        batch = api(f"repos/{repo}/pulls/{number}/files?per_page=100&page={page}")
        assert isinstance(batch, list)
        files += [str(f["filename"]) for f in batch]
        if len(batch) < 100:
            return files
        page += 1


def issue_checker(api: Api, repo: str) -> Callable[[int], bool]:
    def is_issue(number: int) -> bool:
        try:
            found = api(f"repos/{repo}/issues/{number}")
        except subprocess.CalledProcessError:
            return False
        return isinstance(found, dict) and "pull_request" not in found

    return is_issue


def org_issue_checker(api: Api) -> Callable[[str, int], bool]:
    """Whether another repository of the organisation has that issue. The workflow's token reaches only the
    repository it runs in, so a private one answers 404 whether the issue exists or not: a link that cannot be read
    counts, and one that reads as a pull request does not."""

    def is_org_issue(other: str, number: int) -> bool:
        try:
            found = api(f"repos/{other}/issues/{number}")
        except subprocess.CalledProcessError:
            return True
        return isinstance(found, dict) and "pull_request" not in found

    return is_org_issue


def check(api: Api, repo: str, number: int) -> Verdict:
    pull = api(f"repos/{repo}/pulls/{number}")
    assert isinstance(pull, dict)
    body = str(pull.get("body") or "")
    author = pull.get("user") or {}
    linked = linked_numbers(body, repo) or linked_org_issues(body, repo)
    files = changed_files(api, repo, number) if no_issue_reason(body) and not linked else []
    return decide(body, author, files, repo, issue_checker(api, repo), org_issue_checker(api))


def main(argv: list[str]) -> int:
    if len(argv) != 3 or not argv[2].isdigit():
        print("usage: issue_link.py <owner/repo> <pull request number>", file=sys.stderr)
        return 2
    verdict = check(gh_api, argv[1], int(argv[2]))
    print(plain(verdict.reason) if verdict.ok else annotate(verdict.reason))
    return 0 if verdict.ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
