"""Fails when a Claude skill, agent or CLAUDE.md names a design that was replaced, or any file states a retired rule.

Every OktoPlus repository runs it on each pull request, through oktoplus-ai/.github's org-pull-request.yml and the
agents release it carries in vendor/agents/org-checks/, from the root of the repository it checks. Agents act on what
the plugin and the CLAUDE.md files say, so a replaced decision that lingers there gets rebuilt. It scans those today.
docs/ joins the scan once #964 has removed the leftovers it still describes as running (the Auth0 tenant until #587, the
Mistral code until #1135): add `docs/` to SCANNED then. Dated records keep their history and are never scanned.

    python3 vendor/agents/org-checks/check_stale_terms.py            # from the repository root
    python3 vendor/agents/org-checks/check_stale_terms.py a.md b.md  # only these files

A term is stale unless its paragraph (the lines between two blank lines) names the issue that removes it: Auth0
stays only beside #587, Mistral only beside #1135 (ADR 0035). Some terms are never right: passwordless sign-in (ADR 0023
replaced it), the oktoplus.ai domain (the domain is okto-plus.ai), pages.dev hosts and the 256-screen count (the
canvas holds every board). Exit 1 with one `::error` line per paragraph.

Retired rules are checked in every tracked file, code comments included, except the records and this checker and
its test. Today that is the old half of invariant 10, removed on 1 January 2027 (docs/decisions.md): that staging keep
to synthetic records until hosting and the CDP formality were settled, that a provider be picked for real records,
and the bare order to use only synthetic records, with no subject, that the organisation's default CONTRIBUTING.md
carried.
What goes into staging is the people's decision, not the code's. Tests, seeds and fixtures still use synthetic
data, so "synthetic data" alone is never flagged. The same check keeps out the GitHub organisation's old repository
list, a tfvars file that the guard refuses to let an agent edit: committed settings with no secret live in .tf files
(infra/github/terraform/repository_settings.tf).
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from annotations import error as annotate

# (name, pattern, the issue whose mention makes it current, what to write instead)
TERMS = [
    ("Auth0", re.compile(r"\bauth0\b", re.I), "#587", "Keycloak (ADR 0024); Auth0 only beside #587, which removes it"),
    (
        "Mistral",
        re.compile(r"\bmistral", re.I),
        "#1135",
        "Claude, with Bedrock as the backup route (ADR 0035); Mistral only beside #1135, which removes it",
    ),
    ("passwordless", re.compile(r"\bpasswordless\b", re.I), None, "an identifier and a password (ADR 0023)"),
    ("oktoplus.ai", re.compile(r"(?<![\w-])oktoplus\.ai\b", re.I), None, "okto-plus.ai"),
    ("pages.dev", re.compile(r"\bpages\.dev\b", re.I), None, "the site's own okto-plus.ai address"),
    (
        "256 screens",
        re.compile(r"\b256[ -](screens?|écrans?|boards?)\b", re.I),
        None,
        "the design canvas, without a count",
    ),
]

# (name, pattern, what to write instead). Checked in every tracked file outside RECORDS and SELF.
RETIRED = [
    (
        "the retired no-real-data rule",
        re.compile(
            r"\bstaging (holds|has|runs on|carries) (only )?synthetic data"
            r"|\bstaging only,? on synthetic data"
            r"|\bsynthetic (or anonymi[sz]ed )?data only,? (until|while|before|like everything on staging)\b"
            r"|\bno real (personal )?data (exists|yet|in any environment|until)\b"
            r"|\bwhile no real data\b"
            r"|\bno real personal data\b"
            r"|\bbefore real (personal )?data\b"
            r"|\breal (personal )?data (enters|may enter)\b"
            r"|\bprovider (for|that may see|may see) real data\b"
            r"|\buntil the (hosting decision|CDP formality)\b"
            # The bare order with no subject, "Use synthetic data only.": it reads as a rule for every environment.
            # Tests, seeds, fixtures and demos saying they use synthetic data stay current.
            r"|(?:^|[.!?]\s+)(?:[-*]\s+)?use (?:only )?synthetic data(?: only)?\s*[.;]",
            re.I | re.M,
        ),
        "what is true now: what goes into staging is the people's decision (docs/decisions.md, 2027-01-01), and "
        "which data a provider sees is not an engineering gate (ADR 0035). Give the real reason, or file the gap",
    ),
    (
        "the repository list's old tfvars file",
        re.compile(r"\brepositories\.auto\.tfvars\b", re.I),
        "infra/github/terraform/repository_settings.tf, where the repositories are the default of var.repositories. "
        "Committed settings with no secret go in a .tf file, since the guard refuses an agent any tfvars file",
    ),
]

SCANNED = re.compile(r"^(vendor/agents/.*\.md|(.*/)?CLAUDE\.md)$")
# History, kept as it was written: ADRs, the decision log, dated records.
RECORDS = re.compile(
    r"^(docs/adr/|docs/decisions\.md$|docs/records/|docs/brief/|docs/design/00-gap-report\.md$|docs/design/audit/|"
    # marketing's dated records.
    r"docs/archive/|"
    r"docs/repositories\.md$|backend/services/business/docs/adr/|backend/docs/adr/|"
    # Generated from the code, which says what runs; the code's own names are checked where they are written.
    r"backend/docs/tables\.md$)"
)


# The checker and its test quote the retired phrases on purpose.
SELF = {
    "org-checks/check_stale_terms.py",
    "org-checks/tests/test_check_stale_terms.py",
    "vendor/agents/org-checks/check_stale_terms.py",
}
# A repository's own copy of this check and its test state the retired terms to define them, wherever they sit, as
# the per-repository check this one replaced did for itself.
DEFINERS = {"check_stale_terms.py", "test_check_stale_terms.py"}


def defines_terms(name: str) -> bool:
    return name in SELF or name.rsplit("/", 1)[-1] in DEFINERS


def paragraphs(text: str) -> list[tuple[int, str]]:
    found, start, lines = [], 1, []
    for number, line in enumerate(text.splitlines(), 1):
        if line.strip():
            if not lines:
                start = number
            lines.append(line)
        elif lines:
            found.append((start, "\n".join(lines)))
            lines = []
    if lines:
        found.append((start, "\n".join(lines)))
    return found


def problems(text: str, designs: bool = True, rules: bool = True) -> list[tuple[int, str]]:
    out = []
    for start, para in paragraphs(text):
        for name, pattern, issue, instead in TERMS if designs else []:
            m = pattern.search(para)
            if m and not (issue and issue in para):
                line = start + para[: m.start()].count("\n")
                out.append((line, f"names {name}, a replaced design. Write {instead}."))
        for name, pattern, instead in RETIRED if rules else []:
            m = pattern.search(para)
            if m:
                line = start + para[: m.start()].count("\n")
                out.append((line, f"states {name} as current. Write {instead}."))
    return out


def tracked_files(root: Path) -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return sorted(f for f in set(out.split("\0")) if f and not RECORDS.match(f) and not defines_terms(f))


def scanned_files(root: Path) -> list[str]:
    return [f for f in tracked_files(root) if f.endswith(".md") and SCANNED.match(f)]


def read_text(path: Path) -> str | None:
    """A file's text, or None for a binary file, a file that is gone or a symlink, which could point anywhere on the
    runner."""
    if path.is_symlink():
        return None
    try:
        data = path.read_bytes()
    except (FileNotFoundError, IsADirectoryError):
        return None
    if b"\0" in data[:8192]:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def main(argv: list[str]) -> int:
    root = Path.cwd()
    if argv:
        checks = [(name, True, True) for name in argv]
    else:
        designs = set(scanned_files(root))
        checks = [(name, name in designs, True) for name in tracked_files(root)]
    count = 0
    for name, designs_here, rules_here in checks:
        text = read_text(root / name)
        if text is None:
            continue
        for line, reason in problems(text, designs_here, rules_here):
            print(annotate(reason, file=name, line=line))
            count += 1
    if count:
        print(
            f"{count} stale term(s). Records (ADRs, decisions.md, docs/records/) keep history; everything else says "
            "what is true now."
        )
        return 1
    print(
        f"No replaced design named in the skills, agents and CLAUDE.md files, and no retired rule stated in "
        f"{len(checks)} files."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
