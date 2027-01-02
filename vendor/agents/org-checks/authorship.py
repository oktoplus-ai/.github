"""Whether a pull request carries its people's own identity and no AI attribution, as root CLAUDE.md requires.

The guard (vendor/agents/plugins/oktoplus/guard/guard.py, from oktoplus-ai/agents) stops these mistakes on a
teammate's machine, but only when the plugin runs there. This check holds the rule on the server, for every pull
request however it was made:

1. The title, the description and the branch name carry no AI attribution.
2. Every commit's message carries none either: no Co-Authored-By or Assisted-by naming an AI or a model, no
   "Generated with" line, no session link.
   The title, the description and every commit message that names Claude, Anthropic or an AI assistant in words
   that do not read as the product's own use of a model fail too, until the author rewords it or confirms it is
   about the product with a line "AI-mention: product" (guard.unconfirmed_mention). A credit fails either way.
3. Every commit is authored by a person: GitHub links the commit's author email to a user account (not a bot), and
   that person can write to the repository, so is on the team. The committer is a person too, or GitHub itself
   (`web-flow`, for a commit made on github.com such as "Update branch").

The one exemption: an exempt bot's own commits on its own pull request, Dependabot's and the release app's, each
matched by login and user id (exempt_bots.py). Their title, description and commit messages are still read.

Limits: identity comes from the author email GitHub maps to an account, not from a signature, so a commit can
claim a teammate's email; the title and description are read when the job runs, so after editing them re-run it.
An edit is also checked on its own by the Attribution workflow (attribution_event.py), as are issues, comments,
reviews and releases.

The patterns are the guard's own (attribution, unconfirmed_mention, is_ai, branch_problem), imported from the
plugin, so the hook and CI never disagree. They read text after folding look-alike letters, accents and invisible
characters (guard.fold).

    python3 vendor/agents/org-checks/authorship.py <owner/repo> <pull request number>   # exit 0 passes, 1 not

Standard library only; asks GitHub through the gh CLI with GH_TOKEN (contents, pull-requests and metadata read).
Used by the organisation checks every repository runs (oktoplus-ai/.github's org-pull-request.yml, from the agents
release it carries in vendor/agents/org-checks/); tested in org-checks/tests/test_authorship.py.
"""

from __future__ import annotations

import json
import subprocess
import sys
import types
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from annotations import error as annotate
from exempt_bots import exempt_bot

HERE = Path(__file__).resolve().parent
# In a release build the guard sits in the oktoplus plugin beside this folder (vendor/agents/plugins/oktoplus/guard);
# in agents' own source it is guard/ at the root. The checks always import the guard of the same release.
GUARD = next(
    (
        p
        for p in (HERE.parent / "plugins" / "oktoplus" / "guard" / "guard.py", HERE.parent / "guard" / "guard.py")
        if p.is_file()
    ),
    HERE.parent / "guard" / "guard.py",
)
WEB_FLOW = "web-flow"
WRITERS = {"admin", "maintain", "write"}

Api = Callable[[str], object]


def load_guard():
    # Compiled from its source: no bytecode is read from, or written into, vendor/agents (verify refuses any).
    module = types.ModuleType("oktoplus_guard")
    module.__file__ = str(GUARD)
    sys.modules[module.__name__] = module
    exec(compile(GUARD.read_text(encoding="utf-8"), str(GUARD), "exec"), module.__dict__)
    return module


guard = load_guard()


def text_problems(where: str, text: str, confirmed_in: str = "") -> list[str]:
    match = guard.attribution(text or "")
    if match:
        return [f"{where} carries AI attribution ({match.group(0).strip()[:60]!r}). Remove it."]
    mention = guard.unconfirmed_mention(text or "", confirmed_in)
    if mention:
        return [f"{where} {guard.MENTION_REASON.format(what=mention.group(0).strip()[:40])}"]
    return []


def person_problem(api: Api, repo: str, role: str, user: dict | None, name: str, email: str) -> str:
    """Why this commit author or committer is not a person on the team, or "" when they are."""
    if guard.is_ai(name, email):
        return f"is {role} as {name} <{email}>, an AI. Commits carry the person's own identity."
    if not user:
        return (
            f"is {role} as {name} <{email}>, an email no GitHub account has. Add it to your GitHub account "
            "(Settings, Emails) or commit with the email that account has, then amend the commit."
        )
    login, kind = str(user.get("login") or ""), str(user.get("type") or "")
    if role == "committed" and login == WEB_FLOW:
        return ""
    if kind != "User" or guard.is_ai(login):
        return f"is {role} by {login}, a {kind or 'non-person'} account. Commits carry a person's identity."
    try:
        found = api(f"repos/{repo}/collaborators/{login}/permission")
    except subprocess.CalledProcessError:
        found = {}
    permission = str((found or {}).get("permission") or "") if isinstance(found, dict) else ""
    if permission not in WRITERS:
        return f"is {role} by {login}, who cannot write to {repo}. Commits carry a teammate's own identity."
    return ""


def commits(api: Api, repo: str, number: int) -> list[dict]:
    found: list[dict] = []
    page = 1
    while True:
        batch = api(f"repos/{repo}/pulls/{number}/commits?per_page=100&page={page}")
        assert isinstance(batch, list)
        found += batch
        if len(batch) < 100:
            return found
        page += 1


def check(api: Api, repo: str, number: int) -> list[str]:
    pull = api(f"repos/{repo}/pulls/{number}")
    assert isinstance(pull, dict)
    opener_bot = exempt_bot(pull.get("user"))
    title, body = str(pull.get("title") or ""), str(pull.get("body") or "")
    problems = text_problems("The title", title, confirmed_in=body)
    problems += text_problems("The description", body)
    branch = str((pull.get("head") or {}).get("ref") or "")
    if guard.branch_problem(branch):
        problems.append(
            f"The branch name {branch!r} credits an AI. Open the pull request from a branch named for the change."
        )
    found = commits(api, repo, number)
    if len(found) < int(pull.get("commits") or 0):
        problems.append(
            f"The pull request has {pull['commits']} commits and GitHub lists only {len(found)}, so "
            "they cannot all be checked. Split it into smaller pull requests."
        )
    for c in found:
        sha = str(c.get("sha") or "")[:9]
        detail = c.get("commit") or {}
        problems += text_problems(f"Commit {sha}'s message", str(detail.get("message") or ""))
        author, committer = c.get("author"), c.get("committer")
        if opener_bot and exempt_bot(author) == opener_bot:
            continue
        for role, user, who in (
            ("authored", author, detail.get("author") or {}),
            ("committed", committer, detail.get("committer") or {}),
        ):
            problem = person_problem(api, repo, role, user, str(who.get("name") or ""), str(who.get("email") or ""))
            if problem:
                problems.append(f"Commit {sha} {problem}")
    return problems


def gh_api(path: str) -> object:
    out = subprocess.run(["gh", "api", path], check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def main(argv: list[str]) -> int:
    if len(argv) != 3 or not argv[2].isdigit():
        print("usage: authorship.py <owner/repo> <pull request number>", file=sys.stderr)
        return 2
    problems = check(gh_api, argv[1], int(argv[2]))
    for p in problems:
        print(annotate(p))
    if problems:
        print(
            "Commits and pull requests carry their people's own identity and no AI attribution (CLAUDE.md). Fix "
            "the commits (git commit --amend --reset-author, or git rebase to reword), push, and this job reruns."
        )
        return 1
    print("Every commit is a teammate's own, and nothing credits an AI.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
