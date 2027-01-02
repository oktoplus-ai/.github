"""Whether a repository carries the agent setup of the one release the organisation checks run from.

The organisation's required workflow (oktoplus-ai/.github's org-pull-request.yml) runs every check from the agents
release that oktoplus-ai/.github carries on its main branch, the "organisation build". This check holds the
repository under test to that same release, so its guard, its rules and its CI's rules can never differ:

- the organisation build is itself a release's: a vX.Y.Z other than v0.0.0, with the COMMIT of its tag;
- the repository carries vendor/agents/ (only oktoplus-ai/agents, which builds the setup from source, does not) and
  is listed in the release's consumers.json;
- its vendor/agents/VERSION names the organisation build's release;
- the parts every repository shares (VERSION, COMMIT, README.md, org-checks/ and plugins/oktoplus/) are byte for
  byte the organisation build's, with no symbolic link; its marketplace lists exactly the
  plugins consumers.json gives it, each from ./plugins/<name>; and nothing else is there but those plugins;
- its .claude/settings.json sets only the keys in SETTINGS_KEYS, loads no marketplace but oktoplus, from
  ./vendor/agents, turns on exactly its plugins and nothing else, turns attribution off, never bypasses permission
  prompts, and denies everything rules/settings-deny.json lists; and it tracks no .claude/settings.local.json, which
  would override all of that.

A plugin other than oktoplus (oktoplus-platform) is checked file by file by the verify action in the repository's
own CI, which rebuilds it from the pinned release.

The one case where the build under test may differ from the organisation build is oktoplus-ai/.github's own bump,
since its main is the organisation build. There the pull request must be the release app's own, opened by it, with
every commit authored by it and signed by GitHub (the release workflow commits through GitHub's API, so GitHub signs
it; nobody else can make a verified commit in the app's name), touching only vendor/agents/, .claude/settings.json
and .github/workflows/. A rollback is the release workflow run for the older tag, never a hand edit.

    python3 vendor/agents/org-checks/agents_setup.py <owner/repo> <checkout> <organisation build> [pull request]

Standard library only, Python 3.9 or later. Asks GitHub through the gh CLI with GH_TOKEN for the pull request, its
commits and its files, only in .github's bump case. Exit 1 with one `::error` line per problem.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from annotations import error as annotate
from annotations import plain
from exempt_bots import RELEASE_APP, exempt_bot

SOURCE_REPO = "agents"
ORG_REPO = ".github"
VENDOR = Path("vendor") / "agents"
SETTINGS = Path(".claude") / "settings.json"
LOCAL_SETTINGS = Path(".claude") / "settings.local.json"
SHARED = ("VERSION", "COMMIT", "README.md", "org-checks", "plugins/oktoplus")
MARKETPLACE = "oktoplus"
RELEASE = re.compile(r"^v\d+\.\d+\.\d+$")
BUMP_PATHS = re.compile(r"^(vendor/agents/.+|\.claude/settings\.json|\.github/workflows/[^/]+\.ya?ml)$")
WEB_FLOW = "web-flow"
MAX_COMMITS = 250  # GitHub lists at most this many commits of a pull request
# The only top-level keys a repository's settings may hold. Anything else could run code, turn hooks off or change
# the guard's environment (hooks, disableAllHooks, env, statusLine, apiKeyHelper...). consumer.py imports this list,
# so a change of it is a reviewed change in agents.
SETTINGS_KEYS = {
    "$schema",
    "attribution",
    "includeCoAuthoredBy",
    "permissions",
    "extraKnownMarketplaces",
    "enabledPlugins",
    "outputStyle",
    "cleanupPeriodDays",
}

Api = Callable[[str], object]


def rules_dir(build: Path) -> Path:
    """The rules of a build: the oktoplus plugin's copy in a release build, rules/ at the root in agents' source."""
    for rules in (build / "plugins" / "oktoplus" / "rules", build / "rules"):
        if rules.is_dir():
            return rules
    raise SystemExit(f"{build} has no rules")


def shared_deny(build: Path) -> list[str]:
    return list(json.loads((rules_dir(build) / "settings-deny.json").read_text(encoding="utf-8"))["deny"])


def plugins_of(build: Path, repo: str) -> list[str] | None:
    """The plugins the release's consumers.json gives repo, or None when it does not list it."""
    for path in (build / "org-checks" / "consumers.json", build / "adapters" / "claude-code" / "consumers.json"):
        if path.is_file():
            entry = json.loads(path.read_text(encoding="utf-8"))["repositories"].get(repo)
            return list(entry["plugins"]) if entry else None
    raise SystemExit(f"{build} has no consumers.json")


def files_under(root: Path, rel: str) -> tuple[dict[str, str], list[str]]:
    """Every file under root/rel by its path relative to root, with its sha256; and every symbolic link or odd entry.
    The mode is not compared: the release app commits through GitHub's API, which writes every file as 100644, and
    every hook runs its script through python3, never as an executable."""
    files: dict[str, str] = {}
    odd: list[str] = []
    base = root / rel
    paths = [base] if base.is_file() or base.is_symlink() else sorted(base.rglob("*")) if base.is_dir() else []
    for path in paths:
        name = path.relative_to(root).as_posix()
        if path.is_symlink():
            odd.append(f"vendor/agents/{name} is a symbolic link")
        elif path.is_file():
            files[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        elif not path.is_dir():
            odd.append(f"vendor/agents/{name} is not a regular file")
    return files, odd


def marketplace_problems(vendor: Path, names: list[str]) -> list[str]:
    try:
        market = json.loads((vendor / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        entries = [(str(p["name"]), p["source"]) for p in market["plugins"]]
    except (OSError, ValueError, KeyError, TypeError):
        return ["vendor/agents/.claude-plugin/marketplace.json is missing or unreadable"]
    want = [(name, f"./plugins/{name}") for name in names]
    if market.get("name") != MARKETPLACE or entries != want:
        return [
            f"vendor/agents/.claude-plugin/marketplace.json must list exactly {', '.join(names)}, each from "
            "./plugins/<name>, as the release's consumers.json gives this repository"
        ]
    return []


def build_problems(vendor: Path, org: Path, names: list[str]) -> list[str]:
    problems: list[str] = []
    want: dict[str, str] = {}
    have: dict[str, str] = {}
    for rel in SHARED:
        w, _ = files_under(org, rel)
        h, odd = files_under(vendor, rel)
        want.update(w)
        have.update(h)
        problems += odd
    problems += [f"vendor/agents/{n} is missing" for n in sorted(want.keys() - have.keys())]
    problems += [f"vendor/agents/{n} is not part of the release" for n in sorted(have.keys() - want.keys())]
    problems += [
        f"vendor/agents/{n} differs from the release" for n in sorted(want.keys() & have.keys()) if want[n] != have[n]
    ]
    problems += marketplace_problems(vendor, names)
    # Anything outside the shared parts is one of this repository's other plugins, or the marketplace's own files.
    allowed = {"MANIFEST.sha256", ".claude-plugin/marketplace.json"}
    for path in sorted(vendor.rglob("*")):
        rel = path.relative_to(vendor).as_posix()
        if any(rel == s or rel.startswith(s + "/") for s in SHARED):
            continue
        if path.is_symlink():
            problems.append(f"vendor/agents/{rel} is a symbolic link")
            continue
        if not path.is_file() or rel in allowed:
            continue
        parts = rel.split("/")
        if not (len(parts) > 2 and parts[0] == "plugins" and parts[1] in names and parts[1] != MARKETPLACE):
            problems.append(f"vendor/agents/{rel} is not part of the release")
    return problems


def settings_problems(checkout: Path, org: Path, names: list[str]) -> list[str]:
    problems: list[str] = []
    if (checkout / LOCAL_SETTINGS).exists():
        problems.append(
            ".claude/settings.local.json is committed. It overrides .claude/settings.json and could turn the guard "
            "off, so it stays on each person's machine: remove it from git"
        )
    path = checkout / SETTINGS
    try:
        settings = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return [*problems, ".claude/settings.json is missing or is not JSON: run agents' consumer.py sync"]
    if not isinstance(settings, dict):
        return [*problems, ".claude/settings.json is not a JSON object"]
    extra = sorted(set(settings) - SETTINGS_KEYS)
    if extra:
        problems.append(f".claude/settings.json may not set {', '.join(extra)}: it could turn the guard off")
    markets = settings.get("extraKnownMarketplaces") or {}
    if markets != {MARKETPLACE: {"source": {"source": "directory", "path": f"./{VENDOR.as_posix()}"}}}:
        problems.append(
            ".claude/settings.json must load the oktoplus marketplace from ./vendor/agents, and no other: another "
            "marketplace's plugin could run hooks of its own"
        )
    if (settings.get("enabledPlugins") or {}) != {f"{name}@{MARKETPLACE}": True for name in names}:
        problems.append(f".claude/settings.json must turn on exactly {', '.join(f'{n}@{MARKETPLACE}' for n in names)}")
    attribution = settings.get("attribution")
    if not isinstance(attribution, dict) or attribution.get("commit") != "" or attribution.get("pr") != "":
        problems.append('.claude/settings.json must turn attribution off: "attribution": {"commit": "", "pr": ""}')
    permissions = settings.get("permissions") or {}
    if not isinstance(permissions, dict):
        return [*problems, ".claude/settings.json permissions must be an object"]
    if permissions.get("defaultMode") == "bypassPermissions":
        problems.append(".claude/settings.json may not bypass permission prompts (defaultMode bypassPermissions)")
    deny = set(permissions.get("deny") or [])
    missing = [d for d in shared_deny(org) if d not in deny]
    if missing:
        more = " and more" if len(missing) > 6 else ""
        problems.append(f".claude/settings.json does not deny {', '.join(missing[:6])}{more}: run consumer.py sync")
    return problems


def gh_api(path: str) -> object:
    return json.loads(subprocess.run(["gh", "api", path], check=True, capture_output=True, text=True).stdout)


def paged(api: Api, path: str) -> list[dict]:
    found: list[dict] = []
    page = 1
    while True:
        batch = api(f"{path}?per_page=100&page={page}")
        if not isinstance(batch, list):
            raise ValueError(path)
        found += batch
        if len(batch) < 100:
            return found
        page += 1


def release_app_bump(api: Api, repo: str, number: int) -> str | None:
    """Why this pull request is not the release app's own bump, or None when it is."""
    pull = api(f"repos/{repo}/pulls/{number}")
    if not isinstance(pull, dict) or exempt_bot(pull.get("user")) != RELEASE_APP:
        return "only the release app's bump may change vendor/agents/ here"
    if int(pull.get("commits") or 0) > MAX_COMMITS:
        return f"it has more than {MAX_COMMITS} commits, more than GitHub lists"
    try:
        commits = paged(api, f"repos/{repo}/pulls/{number}/commits")
        files = paged(api, f"repos/{repo}/pulls/{number}/files")
    except (ValueError, subprocess.CalledProcessError):
        return "its commits or files could not be read"
    for commit in commits:
        sha = str(commit.get("sha", ""))[:7]
        committer = commit.get("committer") or {}
        signed = ((commit.get("commit") or {}).get("verification") or {}).get("verified") is True
        if exempt_bot(commit.get("author")) != RELEASE_APP:
            return f"commit {sha} is not authored by the release app"
        if not signed or (exempt_bot(committer) != RELEASE_APP and committer.get("login") != WEB_FLOW):
            return f"commit {sha} is not signed by GitHub for the release app"
    outside = [str(f.get("filename")) for f in files if not BUMP_PATHS.match(str(f.get("filename") or ""))]
    if outside:
        return f"it also changes {', '.join(outside[:5])}, which a bump never touches"
    return None


def org_build_problems(org: Path) -> list[str]:
    version = (org / "VERSION").read_text(encoding="utf-8").strip() if (org / "VERSION").is_file() else ""
    commit = (org / "COMMIT").read_text(encoding="utf-8").strip() if (org / "COMMIT").is_file() else ""
    if not RELEASE.match(version) or version == "v0.0.0" or not re.fullmatch(r"[0-9a-f]{40}", commit):
        return [
            f"The organisation build (oktoplus-ai/.github main) is {version or 'unnamed'}, not a release's build "
            "with its tag's COMMIT. Run agents' release workflow for the current release."
        ]
    return []


def check(repo: str, checkout: Path, org: Path, number: int | None, api: Api = gh_api) -> list[str]:
    name = repo.split("/", 1)[-1]
    if name == SOURCE_REPO:
        print(f"{repo} builds the agent setup from source and tests it in its own CI; it carries no vendor/agents/.")
        return []
    problems = org_build_problems(org)
    if problems:
        return problems
    vendor = checkout / VENDOR
    if not (vendor / "VERSION").is_file():
        return [
            "This repository carries no vendor/agents/, so no guard runs in its sessions. Every repository carries the "
            "agents release (oktoplus-ai/agents README, Release and roll back): add it to consumers.json there, then "
            "open the first copy with consumer.py sync."
        ]
    version = (vendor / "VERSION").read_text(encoding="utf-8").strip()
    org_version = (org / "VERSION").read_text(encoding="utf-8").strip()
    if name == ORG_REPO and version != org_version:
        if number is None:
            return [f"vendor/agents is {version}, not the organisation build's {org_version}, outside a pull request"]
        why = release_app_bump(api, repo, number)
        if why:
            return [f"vendor/agents moves from {org_version} to {version}, but {why}. Run agents' release workflow."]
        print(plain(f"The release app's own signed bump of {repo} to {version}."))
        names = plugins_of(vendor, repo) or []
        return marketplace_problems(vendor, names) + settings_problems(checkout, vendor, names)
    if version != org_version:
        return [
            f"vendor/agents is {version}, but the organisation checks run from {org_version} (.github main). "
            f"Merge this repository's bump to {org_version}, then update this branch and re-run."
        ]
    names = plugins_of(org, repo)
    if names is None:
        return [
            f"{repo} is not in the release's consumers.json: add it in oktoplus-ai/agents with the plugins it loads"
        ]
    problems += build_problems(vendor, org, names)
    problems += settings_problems(checkout, org, names)
    if not problems:
        print(
            plain(f"{repo}: vendor/agents is {version}, the release the organisation checks run from; settings load it")
        )
    return problems


def main(argv: list[str]) -> int:
    if len(argv) not in (4, 5) or (len(argv) == 5 and not argv[4].isdigit()):
        print("usage: agents_setup.py <owner/repo> <checkout> <organisation build> [pull request]", file=sys.stderr)
        return 2
    number = int(argv[4]) if len(argv) == 5 else None
    problems = check(argv[1], Path(argv[2]).resolve(), Path(argv[3]).resolve(), number)
    for problem in problems:
        print(annotate(problem))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
