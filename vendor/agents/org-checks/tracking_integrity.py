#!/usr/bin/env python3
"""Hold the plan on GitHub to the rules of docs/tracking.md, and keep one issue that lists what breaks them.

The Tracking workflow (.github/workflows/tracking.yml) runs it on issue events and once a day:

    tracking_integrity.py check
        Reads the project and the open issues of every repository it tracks and prints every breach as Markdown.
        Changes nothing.
        Exits 0 either way.
    tracking_integrity.py now [--write]
        Prints the block of docs/now.md that comes from the board (the top-level epics by Rank and the P0 epic's
        order), or with --write puts it between the block's markers in docs/now.md. The board is the one source:
        change the board, then run this in a pull request.
    tracking_integrity.py sync --run-url URL [--comment]
        Fixes what is mechanical, then opens, rewrites or closes the one pinned "Tracking needs attention" issue
        (label `tracking-integrity`). With --comment (the daily run) it also comments once when the list changed
        since its last comment, so a new breach reaches people without a comment per issue event.

It tracks every repository of the org whose issues are turned on and that is not archived, so a new repository is
covered the day it is created. A repository with issues turned off has nothing to track and is skipped. The pinned
issue lives in HOME. An issue of another repository is written in full, `oktoplus-ai/marketing#31`, in the pinned
issue and in an epic's order.

What it fixes on its own, because there is only one right answer:
  - a closed issue or pull request whose Status is not Done is set to Done;
  - an open item with no Status is set to Backlog;
  - an open issue with no Priority under an epic that has one gets the epic's (a child carries its epic's Priority),
    so what bots file under an epic (flaky tests and nightly failures under #1110) needs no hand;
  - an open issue of a tracked repository that is not on the project GRACE after it was filed is added to it (the
    project's own auto-add has had its chance by then);
  - an access request or this check's own issue on the project is archived there (they are not work).

What it lists for a person, because it needs judgement:
  - a repository whose issues the check had to add in the last day, because the project has no auto-add workflow
    for it;
  - an open issue with no type, no Priority, or no parent epic (Epics and Decisions need no parent);
  - a parent that is not an Epic;
  - an epic at P0 or P1 with no order, an open child missing from an epic's order (once the epic has
    one), a Design item in the engineering order or the other way round, and an open issue in an epic's order
    that is not its sub-issue;
  - a child whose Priority differs from its epic's (Design items may carry P0 for the next epic);
  - an open top-level epic with no Rank, a Rank on anything else (a child epic's place is its parent's order),
    and anything but exactly one top-level P0 epic;
  - an epic with more than EPIC_LIMIT sub-issues, which must split into child epics before GitHub's limit of 100;
  - an item Ready that cannot be: an Epic or a Decision, blocked by an open issue, labelled `design` while its
    board waits, or a Feature or Task that does not name its screens and contract;
  - an open item marked Done;
  - a P0 epic whose engineering order, followed through its child epics, has nothing Ready, In progress or In
    review;
  - docs/now.md on main whose block from the board disagrees with the board: another top-level epic, Rank or
    order, or an open item of the P0 epic's order missing or out of place (closed items may linger until the next
    `now --write`, and titles are not compared);
  - an open issue that names a skill or agent (`oktoplus:ship-pr`) no plugin has, or a repository path in a code
    span that its repository does not have and that is not marked `(new)` right after it.

An issue filed less than GRACE ago is left out of the filing rules, so the person filing it has time to set its
fields. The rules are platform's docs/tracking.md, the organisation's one plan; change both together.
Standard library only; GitHub through `gh`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

ORG = "oktoplus-ai"
PROJECT = 1
HOME = "oktoplus-ai/platform"  # holds the pinned issue
APP = "oktoplus-tracking"  # the app's login; GraphQL names a bot without "[bot]"
MISSED = timedelta(days=1)  # how long an issue the check had to add keeps its repository on the list
LABEL = "tracking-integrity"
TITLE = "Tracking needs attention"
MARKER = "<!-- tracking-integrity:fingerprint="
COMMENTED = "<!-- tracking-integrity:commented="
EXEMPT_LABELS = {"access-request", LABEL}
GRACE = timedelta(minutes=30)
NEEDS_PARENT = {"Feature", "Task", "Bug", "Design"}
NEVER_READY = {"Epic", "Decision"}
NAMES_SCREENS_AND_CONTRACT = {"Feature", "Task"}
PICKABLE = {"Ready", "In progress", "In review"}
ORDERED = {"P0 Now", "P1 Next"}
# GitHub refuses a 101st sub-issue. An epic past this many splits into child epics by area (docs/tracking.md).
EPIC_LIMIT = 80
ORDER_ITEM = re.compile(r"^\s*\d+\.\s+(?:~~)?(?:([\w.-]+/[\w.-]+))?#(\d+)\b")
# A standing epic that bots file into (#1110) states its order as a rule, on a line of its own: "Order: ...".
STANDING = re.compile(r"(?m)^\s*Order:\s*\S")
HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$")
SCREENS = re.compile(r"(?im)^\s*(?:#+\s*)?(?:\*\*)?screens?\b")
CONTRACT = re.compile(r"(?im)^\s*(?:#+\s*)?(?:\*\*)?contract\b|\bcontract:")
# docs/now.md's block that comes from the board, between these two lines.
NOW_PAGE = "docs/now.md"
NOW_START = "<!-- board:start -->"
NOW_END = "<!-- board:end -->"
NOW_COMMAND = "python3 vendor/agents/org-checks/tracking_integrity.py now --write"
NOW_RANK_ROW = re.compile(r"^\|\s*([\d.]+)\s*\|\s*\[([\w./-]*#\d+)\]")
NOW_ORDER_ROW = re.compile(r"^\s*\d+\.\s+\[([\w./-]*#\d+)\]")
# A skill or agent of the agent setup, `plugin:name`, and where the plugins keep them in a repository's tree.
SKILL_REF = re.compile(r"(?<![\w/.:-])(oktoplus(?:-[a-z]+)*):([a-z][a-z0-9-]*[a-z0-9])")
PLUGIN_FILE = re.compile(r"(?:^|/)plugins/([\w-]+)/(?:skills/([\w-]+)/SKILL\.md|agents/([\w-]+)\.md)$")
CODE_SPAN = re.compile(r"`([^`\n]+)`(\s*\(new\))?")
# Indentation is spaces and tabs only: `\s*` would also take newlines, and a body of blank lines made it quadratic.
FENCE = re.compile(r"(?ms)^[ \t]*(```|~~~).*?^[ \t]*\1")
FILE_NAME = re.compile(r"/[\w@+-][\w.@+-]*\.[A-Za-z][A-Za-z0-9]{0,5}$")
PATH_TOKEN = re.compile(r"^[\w.@-]+(?:/[\w.@()\[\]+-]+)+$")

Gh = Callable[[list[str]], str]
Key = tuple[str, int]  # (repository, issue number)


def ref(repo: str, number: int) -> str:
    """How an issue is written: `#N` in HOME, `owner/name#N` elsewhere, which GitHub links from any repository."""
    return f"#{number}" if repo == HOME else f"{repo}#{number}"


@dataclass(frozen=True)
class Item:
    """A project item: an issue or a pull request, with its board fields."""

    item_id: str
    kind: str
    repo: str
    number: int
    open: bool
    status: str | None
    priority: str | None
    rank: float | None
    added_at: datetime | None = None
    added_by: str | None = None

    @property
    def handle(self) -> Key:
        return (self.repo, self.number)


@dataclass(frozen=True)
class Issue:
    """An open issue of a tracked repository. Sub-issues and blockers carry their own repository."""

    node_id: str
    repo: str
    number: int
    title: str
    created_at: datetime
    type: str | None
    parent: Key | None
    parent_type: str | None
    labels: frozenset[str]
    body: str = ""
    sub_issues: tuple[tuple[Key, bool, str | None], ...] = ()
    blocked_by: tuple[tuple[Key, bool], ...] = ()
    sub_issue_total: int = 0  # open and closed, as GitHub counts them against its limit

    @property
    def handle(self) -> Key:
        return (self.repo, self.number)

    @property
    def ref(self) -> str:
        return ref(self.repo, self.number)


@dataclass
class Snapshot:
    project_id: str | None
    status_field: tuple[str, dict[str, str]] | None
    items: list[Item]
    issues: list[Issue]
    project_error: str | None = None
    repos: tuple[str, ...] = ()  # every repository tracked, with or without an open issue
    priority_field: tuple[str, dict[str, str]] | None = None
    now_page: str | None = None  # docs/now.md on HOME's main, None when it could not be read
    trees: dict[str, frozenset[str]] = field(default_factory=dict)  # every path of each repository's main


@dataclass(frozen=True, order=True)
class Breach:
    rule: str
    number: int
    text: str


@dataclass(frozen=True)
class Fix:
    action: str  # "status", "priority", "add" or "archive"
    number: int
    target: str  # item id, or issue node id for "add"
    value: str = ""
    text: str = ""


@dataclass
class Report:
    breaches: list[Breach] = field(default_factory=list)
    fixes: list[Fix] = field(default_factory=list)


RULES = {
    "board": (
        "The project could not be read",
        "Status, Priority and Rank were not checked and nothing on the project was fixed. The check needs the "
        '`OktoPlus tracking` app: infra/github/README.md, "The tracking app".',
    ),
    "auto-add": (
        "Issues the project did not add on its own",
        "The check added these. Give their repository its own Auto-add to project workflow in the project's "
        "Workflows, filtered to `is:issue`, as docs/tracking.md says for every new repository.",
    ),
    "type": ("No type", "Set the issue type: Epic, Feature, Task, Bug, Design or Decision."),
    "priority": ("No Priority", "Set Priority on the project. A child carries its epic's priority."),
    "parent": ("No parent epic", 'Set the parent with GitHub\'s sub-issue link. "Part of #N" is not a link.'),
    "parent-type": ("Parent is not an Epic", "Move the issue under the epic it serves."),
    "no-order": (
        "An epic at P0 or P1 with no order",
        "Write its children's order in its body as a numbered list of issue numbers (docs/tracking.md, rule 3).",
    ),
    "order": (
        "Missing from its epic's order",
        "Add it to the epic's numbered order, or to its `## Design` list if it is a Design item.",
    ),
    "lane": (
        "In the wrong list of its epic",
        "Design items go in the epic's `## Design` list; everything else in the engineering order.",
    ),
    "stray": ("In an epic's order but not its sub-issue", "Set the parent, or take it out of the order."),
    "epic-priority": (
        "Priority differs from its epic",
        "A child carries its epic's Priority (docs/tracking.md, rule 4).",
    ),
    "rank": (
        "Rank is wrong",
        "Only top-level epics carry a Rank, and every open one has one. A child epic's place is its parent's order. "
        "Only Elias sets ranks.",
    ),
    "p0": ("Not exactly one P0 epic", "Only Elias changes priorities; ask him which epic is being built."),
    "epic-size": (
        f"An epic with more than {EPIC_LIMIT} sub-issues",
        "GitHub stops at 100. Split it into child epics by area under it, move each sub-issue under the right one, "
        "and make its order list the child epics (docs/tracking.md, rule 3).",
    ),
    "ready": (
        "Ready but cannot be picked",
        "Move it back to Backlog, or fix what it lacks (docs/definition-of-done.md, Ready).",
    ),
    "done-open": ("Done but still open", "Close it with a one-line reason, or move it back to where it stands."),
    "pick": ("Nothing to pick in the P0 epic", "Make the next item in the P0 epic's order Ready (docs/tracking.md)."),
    "now": (
        "docs/now.md disagrees with the board",
        f"The board is the one source. Run `{NOW_COMMAND}` on a fresh branch and merge it in a pull request.",
    ),
    "stale-ref": (
        "Names a skill, agent or path that does not exist",
        "Fix the name in the issue. A file or folder the work will create is marked `(new)` right after it.",
    ),
}


def order_lists(body: str, repo: str = HOME) -> tuple[list[Key], list[Key]]:
    """An epic's engineering order and its Design list, as issues in the order written.

    A numbered item whose text starts with an issue reference (`1. #1095 ...`, `~~#1095~~` once done, or
    `oktoplus-ai/marketing#31` for another repository) is in the order. `#N` is an issue of the epic's own `repo`.
    Items under a heading whose text starts with "Design" are in the Design list until the next heading.
    """
    order: list[Key] = []
    design: list[Key] = []
    in_design = False
    in_fence = False
    for line in body.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        heading = HEADING.match(line)
        if heading:
            in_design = heading.group(1).lower().startswith("design")
            continue
        match = ORDER_ITEM.match(line)
        if match:
            (design if in_design else order).append((match.group(1) or repo, int(match.group(2))))
    return order, design


def _why_not_ready(issue: Issue) -> list[str]:
    reasons = []
    if issue.type in NEVER_READY:
        reasons.append(f"an {issue.type} is never Ready; its children are")
    waiting = [key for key, is_open in issue.blocked_by if is_open]
    if waiting:
        reasons.append("blocked by " + ", ".join(ref(*key) for key in waiting))
    if "design" in issue.labels and issue.type != "Design":
        reasons.append("labelled `design`: its board changes first, so drop the label once Elias validates it")
    if issue.type in NAMES_SCREENS_AND_CONTRACT:
        if not SCREENS.search(issue.body):
            reasons.append("does not name its screens (`Screens: none` if it has none)")
        if not CONTRACT.search(issue.body):
            reasons.append("does not name its contract change (`Contract: none` if there is none)")
    return reasons


def check(snap: Snapshot, now: datetime) -> Report:
    """Every breach of docs/tracking.md in the snapshot, and the fixes that are mechanical."""
    report = Report()
    add = report.breaches.append

    if snap.project_error:
        add(Breach("board", 0, f"GitHub said {_code(snap.project_error)}"))

    tracked = {i.repo for i in snap.issues} | set(snap.repos)
    by_handle = {i.handle: i for i in snap.issues}
    on_board = {i.handle: i for i in snap.items if i.kind == "Issue"}
    board_read = snap.project_id is not None

    if board_read:
        done = snap.status_field[1].get("Done") if snap.status_field else None
        backlog = snap.status_field[1].get("Backlog") if snap.status_field else None
        for item in snap.items:
            name = ref(item.repo, item.number)
            if not item.open and item.status != "Done" and done:
                report.fixes.append(Fix("status", item.number, item.item_id, done, f"{name} closed, set to Done"))
            elif item.open and item.status is None and backlog and item.kind == "Issue":
                report.fixes.append(
                    Fix("status", item.number, item.item_id, backlog, f"{name} had no Status, set to Backlog")
                )
            elif item.open and item.status == "Done" and item.kind == "Issue" and item.repo in tracked:
                add(Breach("done-open", item.number, name))

    plan_issues: list[Issue] = []
    missed: dict[str, list[str]] = {}
    for issue in snap.issues:
        exempt = bool(issue.labels & EXEMPT_LABELS)
        item = on_board.get(issue.handle)
        if exempt:
            if item and board_read:
                report.fixes.append(
                    Fix("archive", issue.number, item.item_id, text=f"{issue.ref} is not work, archived")
                )
            continue
        if board_read and item is None and now - issue.created_at >= GRACE:
            report.fixes.append(Fix("add", issue.number, issue.node_id, text=f"{issue.ref} added to the project"))
            missed.setdefault(issue.repo, []).append(issue.ref)
        elif item is not None and item.added_by == APP and item.added_at and now - item.added_at < MISSED:
            missed.setdefault(issue.repo, []).append(issue.ref)
        plan_issues.append(issue)
    for repo, refs in sorted(missed.items()):
        add(Breach("auto-add", 0, f"{repo}: " + ", ".join(refs)))

    def fields(issue: Issue) -> Item | None:
        return on_board.get(issue.handle)

    fresh = {i.handle for i in plan_issues if now - i.created_at < GRACE}
    epics = [i for i in plan_issues if i.type == "Epic"]

    for issue in plan_issues:
        if issue.handle in fresh:
            continue
        item = fields(issue)
        name = issue.ref
        if issue.type is None:
            add(Breach("type", issue.number, name))
        if board_read and (item is None or item.priority is None):
            epic_priority = _epic_priority(issue, on_board, snap.priority_field)
            if item is not None and epic_priority:
                option, value = epic_priority
                text = f"{name} had no Priority, set to {value} like its epic {ref(*issue.parent)}"
                report.fixes.append(Fix("priority", issue.number, item.item_id, option, text))
            else:
                add(Breach("priority", issue.number, name))
        if issue.type in NEEDS_PARENT or issue.type is None:
            if issue.parent is None:
                add(Breach("parent", issue.number, name))
            elif issue.parent_type != "Epic":
                add(Breach("parent-type", issue.number, f"{name} is under {ref(*issue.parent)}"))
        if issue.type == "Epic" and issue.sub_issue_total > EPIC_LIMIT:
            add(Breach("epic-size", issue.number, f"{name} has {issue.sub_issue_total} sub-issues"))
        if board_read and item is not None:
            child_epic = issue.type == "Epic" and issue.parent_type == "Epic"
            if issue.type == "Epic" and not child_epic and item.rank is None:
                add(Breach("rank", issue.number, f"{name} is an open epic with no Rank"))
            if child_epic and item.rank is not None:
                add(
                    Breach(
                        "rank",
                        issue.number,
                        f"{name} is a child epic of {ref(*issue.parent)} but has Rank {item.rank:g}",
                    )
                )
            if issue.type != "Epic" and item.rank is not None:
                add(Breach("rank", issue.number, f"{name} is not an epic but has Rank {item.rank:g}"))
            if item.status == "Ready":
                reasons = _why_not_ready(issue)
                if reasons:
                    add(Breach("ready", issue.number, f"{name}: " + "; ".join(reasons)))

    for epic in epics:
        order, design = order_lists(epic.body, epic.repo)
        listed = set(order) | set(design)
        children = {h: (is_open, kind) for h, is_open, kind in epic.sub_issues}
        epic_item = fields(epic)
        ordered_now = bool(epic_item and epic_item.priority in ORDERED)
        open_children = [h for h, (is_open, _) in children.items() if is_open and h in by_handle]
        if not listed and STANDING.search(epic.body):
            continue
        if not listed and ordered_now and open_children:
            add(Breach("no-order", epic.number, f"{epic.ref} ({epic_item.priority})"))
        for h, (is_open, kind) in sorted(children.items()):
            if not is_open or h in fresh or h not in by_handle:
                continue
            child = by_handle[h]
            if child.labels & EXEMPT_LABELS:
                continue
            name = child.ref
            if h not in listed:
                if listed:
                    add(Breach("order", child.number, f"{name} under {epic.ref}"))
            elif kind == "Design" and h in order and h not in design:
                add(Breach("lane", child.number, f"{name} is a Design item in {epic.ref}'s engineering order"))
            elif kind != "Design" and h in design and h not in order:
                what = kind or "untyped"
                add(Breach("lane", child.number, f"{name} is in {epic.ref}'s Design list but is a {what}"))
            child_item = fields(child)
            if board_read and epic_item and child_item and epic_item.priority and child_item.priority:
                allowed = {epic_item.priority} | ({"P0 Now"} if kind == "Design" else set())
                if child_item.priority not in allowed:
                    add(
                        Breach(
                            "epic-priority",
                            child.number,
                            f"{name} is {child_item.priority}, its epic {epic.ref} is {epic_item.priority}",
                        )
                    )
        for h in sorted(listed - set(children)):
            if h in by_handle:
                add(Breach("stray", h[1], f"{ref(*h)} in {epic.ref}'s order"))

    if board_read:
        # A child epic carries its parent's Priority, so only top-level epics count here.
        p0 = [e for e in epics if e.parent_type != "Epic" and fields(e) and fields(e).priority == "P0 Now"]
        if len(p0) != 1:
            names = ", ".join(e.ref for e in p0) or "none"
            add(Breach("p0", 0, f"P0 epics: {names}"))
        for epic in p0:
            work = _engineering_work(epic, by_handle)
            statuses = [fields(by_handle[h]).status for h in work if fields(by_handle[h])]
            if not any(status in PICKABLE for status in statuses):
                add(Breach("pick", epic.number, epic.ref))

    if board_read and snap.now_page is not None:
        for text in now_drift(snap.now_page, board_plan(snap)):
            add(Breach("now", 0, text))

    if snap.trees:
        skills = known_skills(snap.trees)
        tails = set().union(*(_suffixes(t) for t in snap.trees.values()))
        for issue in plan_issues:
            if issue.handle in fresh:
                continue
            missing = stale_refs(issue, snap.trees, skills, tails)
            if missing:
                add(Breach("stale-ref", issue.number, f"{issue.ref}: " + ", ".join(_code(m) for m in missing)))

    report.breaches = sorted(set(report.breaches), key=lambda b: (list(RULES).index(b.rule), b.number, b.text))
    return report


# docs/now.md ------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Plan:
    """What the board says comes next: the open top-level epics at P0 and P1 by Rank, and the P0 epic's two lists.
    P2 and P3 epics are later work, on the board's Roadmap view, and stay off docs/now.md."""

    epics: tuple[tuple[float, Key, str, str], ...]  # rank, epic, title, priority
    p0: tuple[Key, str] | None  # the P0 epic and its title
    order: tuple[tuple[Key, str], ...]  # its open engineering items, in order, with titles
    design: tuple[tuple[Key, str], ...]  # its open Design items
    open: frozenset[Key] = frozenset()  # every open issue, so what closed since the page was written may linger


def board_plan(snap: Snapshot) -> Plan:
    by_handle = {i.handle: i for i in snap.issues}
    on_board = {i.handle: i for i in snap.items if i.kind == "Issue"}
    epics = []
    for issue in snap.issues:
        item = on_board.get(issue.handle)
        top = issue.type == "Epic" and issue.parent_type != "Epic"
        if top and item and item.rank is not None and item.priority in ORDERED:
            epics.append((item.rank, issue.handle, issue.title, item.priority or ""))
    epics.sort(key=lambda e: (e[0], e[1]))
    p0s = [e for e in epics if e[3] == "P0 Now"]
    if len(p0s) != 1:
        return Plan(tuple(epics), None, (), (), frozenset(by_handle))
    epic = by_handle[p0s[0][1]]
    order, design = order_lists(epic.body, epic.repo)

    def titled(keys: list[Key]) -> tuple[tuple[Key, str], ...]:
        return tuple((k, by_handle[k].title) for k in keys if k in by_handle)

    return Plan(tuple(epics), (epic.handle, epic.title), titled(order), titled(design), frozenset(by_handle))


def _link(key: Key) -> str:
    return f"[{ref(*key)}](https://github.com/{key[0]}/issues/{key[1]})"


def _one_line(text: str) -> str:
    """A title on one line of the page: a pipe cannot break the table, and no HTML or comment marker in a title (the
    block's own end marker included) reaches the committed page."""
    return " ".join(text.split()).replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")


def render_now(plan: Plan) -> str:
    """The block of docs/now.md that comes from the board, markers included."""
    lines = [
        NOW_START,
        f"<!-- From the project board by `{NOW_COMMAND}`. Never edit it by hand: change the board, then run that. -->",
        "",
        "| Rank | Epic | Priority |",
        "| --- | --- | --- |",
    ]
    lines += [f"| {rank:g} | {_link(key)} {_one_line(title)} | {prio} |" for rank, key, title, prio in plan.epics]
    if plan.p0:
        key, _ = plan.p0
        lines += [
            "",
            f"The engineering order of {_link(key)}, the P0 epic, as its body lists it. Take the first item whose "
            "Status is Ready on the board.",
            "",
        ]
        lines += [f"{n}. {_link(k)} {_one_line(t)}" for n, (k, t) in enumerate(plan.order, 1)] or ["Nothing open."]
        if plan.design:
            lines += ["", "Its Design list, for Elias in the canvas:", ""]
            lines += [f"{n}. {_link(k)} {_one_line(t)}" for n, (k, t) in enumerate(plan.design, 1)]
    lines.append(NOW_END)
    return "\n".join(lines)


def _parse_key(text: str) -> Key:
    repo, _, number = text.partition("#")
    return (repo or HOME, int(number))


def now_page_path(root: Path | None = None) -> Path:
    """docs/now.md of the repository the command runs in, from its root, as the docs say to run it. The script's own
    place says nothing: it runs from agents' org-checks/ and from a repository's vendor/agents/org-checks/."""
    page = (root or Path.cwd()) / NOW_PAGE
    if not page.is_file():
        raise SystemExit(f"No {NOW_PAGE} here. Run it from the root of the repository that has it (platform).")
    return page


def now_block(page: str) -> str | None:
    start, end = page.find(NOW_START), page.find(NOW_END)
    if start < 0 or end < start:
        return None
    return page[start : end + len(NOW_END)]


def now_drift(page: str, plan: Plan) -> list[str]:
    """How docs/now.md's block differs from the board, in words; empty when it agrees.

    Titles are not compared, and an item or epic closed since the block was written may linger, so closing work
    never makes the page wrong; a new Rank, a reordered or extended order, or a missing open item does."""
    block = now_block(page)
    if block is None:
        return [f"{NOW_PAGE} has no `{NOW_START}` block"]
    ranks: list[tuple[float, Key]] = []
    order: list[Key] = []
    design: list[Key] = []
    section = order
    for line in block.splitlines():
        if (row := NOW_RANK_ROW.match(line)) is not None:
            ranks.append((float(row.group(1)), _parse_key(row.group(2))))
        elif line.startswith("Its Design list"):
            section = design
        elif (row := NOW_ORDER_ROW.match(line)) is not None:
            section.append(_parse_key(row.group(1)))
    drift = []
    want = [(rank, key) for rank, key, _, _ in plan.epics]
    have = [(rank, key) for rank, key in ranks if key in plan.open]
    if have != want:
        drift.append(
            "the epics and Ranks: the board has "
            + ", ".join(f"{rank:g} {ref(*key)}" for rank, key in want)
            + "; the page has "
            + (", ".join(f"{rank:g} {ref(*key)}" for rank, key in ranks) or "none")
        )
    for name, listed, board in (("order", order, plan.order), ("Design list", design, plan.design)):
        open_keys = [k for k, _ in board]
        still_open = [k for k in listed if k in plan.open]
        if still_open != open_keys:
            drift.append(
                f"the P0 epic's {name}: the board has "
                + (", ".join(ref(*k) for k in open_keys) or "nothing open")
                + "; the page has "
                + (", ".join(ref(*k) for k in listed) or "nothing")
            )
    return drift


def write_now(page: str, plan: Plan) -> str:
    """docs/now.md with its block replaced by the board's."""
    block = now_block(page)
    if block is None:
        raise SystemExit(f"{NOW_PAGE} has no {NOW_START} ... {NOW_END} block to fill")
    return page.replace(block, render_now(plan))


# References in issues ---------------------------------------------------------------------------------------------


def known_skills(trees: dict[str, frozenset[str]]) -> frozenset[str]:
    """Every `plugin:name` skill or agent that a tracked repository's tree carries (the setup's source in agents,
    and the vendored copy in each consumer)."""
    found = set()
    for paths in trees.values():
        for path in paths:
            match = PLUGIN_FILE.search(path)
            if match:
                found.add(f"{match.group(1)}:{match.group(2) or match.group(3)}")
    return frozenset(found)


def _suffixes(paths: frozenset[str]) -> set[str]:
    """Every path and every tail of it, `a/b/c.py` giving itself, `b/c.py` and `c.py`, so a path written from inside
    an app (`modules/quotes/service.py`) or from another repository's root still matches."""
    tails = set()
    for path in paths:
        parts = path.split("/")
        tails.update("/".join(parts[i:]) for i in range(len(parts)))
    return tails


def stale_refs(
    issue: Issue, trees: dict[str, frozenset[str]], skills: frozenset[str], tails: set[str] | None = None
) -> list[str]:
    """The skills, agents and paths an issue names that do not exist, in the order it names them.

    A skill is any `oktoplus:<name>` or `oktoplus-<plugin>:<name>` in the text. A path is a code span with a slash
    whose first part is a top-level entry of the issue's repository, or whose last part has a file extension; any
    `:12` line suffix or `#L12` anchor is dropped. It exists when the issue's repository has it, or when it is the
    tail of a path in any tracked repository (written from inside an app, or naming another repository's file).
    A path followed by `(new)` is work to create. Fenced code blocks are left alone."""
    text = FENCE.sub("", issue.body)
    found: list[str] = []
    if skills:
        for match in SKILL_REF.finditer(text):
            name = f"{match.group(1)}:{match.group(2)}"
            if name not in skills and name not in found:
                found.append(name)
    paths = trees.get(issue.repo)
    if not paths:
        return found
    if tails is None:
        tails = set().union(*(_suffixes(t) for t in trees.values()))
    top = {p.split("/", 1)[0] for p in paths}
    for match in CODE_SPAN.finditer(text):
        if match.group(2):
            continue
        token = re.sub(r"(?::\d+(?:[-,]\d+)*|#L\d+(?:-L?\d+)?)$", "", match.group(1).strip())
        token = token.removeprefix("./").rstrip("/")
        if not PATH_TOKEN.match(token):
            continue
        if token.split("/", 1)[0] not in top and not FILE_NAME.search(token):
            continue
        if token not in paths and token not in tails and token not in found:
            found.append(token)
    return found


def _epic_priority(
    issue: Issue, on_board: dict[Key, Item], field_: tuple[str, dict[str, str]] | None
) -> tuple[str, str] | None:
    """The option id and name of the Priority an issue takes from its parent epic, if the epic has one."""
    if not field_ or issue.parent is None or issue.parent_type != "Epic":
        return None
    epic = on_board.get(issue.parent)
    option = field_[1].get(epic.priority) if epic and epic.priority else None
    return (option, epic.priority) if option else None


def _engineering_work(epic: Issue, by_handle: dict[Key, Issue]) -> list[Key]:
    """The open items of an epic's engineering order, with each child epic in it replaced by its own order."""
    work: list[Key] = []
    seen = {epic.handle}
    pending = [epic]
    while pending:
        current = pending.pop(0)
        order, _ = order_lists(current.body, current.repo)
        for h in order:
            if h in seen or h not in by_handle:
                continue
            seen.add(h)
            if by_handle[h].type == "Epic":
                pending.append(by_handle[h])
            else:
                work.append(h)
    return work


def _code(text: str) -> str:
    return "`" + " ".join(text.split()).replace("`", "'")[:200] + "`"


def fingerprint(breaches: list[Breach]) -> str:
    joined = "\n".join(f"{b.rule}|{b.number}|{b.text}" for b in breaches)
    return hashlib.sha256(joined.encode()).hexdigest()[:16]


def render(report: Report, run_url: str) -> str:
    """The pinned issue's body: each rule broken, what to do, and the items that break it."""
    lines = [
        "The Tracking check found items that do not follow [`docs/tracking.md`](../blob/main/docs/tracking.md). "
        "Fix them on the issue or the project; the next run rewrites this list and closes this issue when it is "
        "empty. Nothing here is a task of its own.",
        "",
    ]
    current = None
    for breach in report.breaches:
        if breach.rule != current:
            current = breach.rule
            heading, how = RULES[current]
            lines += ["", f"### {heading}", "", how, ""]
        lines.append(f"- {breach.text}")
    if report.fixes:
        lines += ["", "### Fixed on its own in this run", ""]
        lines += [f"- {fix.text}" for fix in report.fixes]
    lines += ["", f"Run: {run_url}", "", f"{MARKER}{fingerprint(report.breaches)} -->"]
    return "\n".join(lines).replace("\n\n\n", "\n\n").strip() + "\n"


# GitHub ---------------------------------------------------------------------------------------------------------

ITEMS_QUERY = """
query($org: String!, $number: Int!, $cursor: String) {
  organization(login: $org) {
    projectV2(number: $number) {
      id
      field(name: "Status") { ... on ProjectV2SingleSelectField { id options { id name } } }
      priorityField: field(name: "Priority") { ... on ProjectV2SingleSelectField { id options { id name } } }
      items(first: 100, after: $cursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          id
          createdAt
          creator { login }
          status: fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
          priority: fieldValueByName(name: "Priority") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
          rank: fieldValueByName(name: "Rank") { ... on ProjectV2ItemFieldNumberValue { number } }
          content {
            __typename
            ... on Issue { number state repository { nameWithOwner } }
            ... on PullRequest { number state repository { nameWithOwner } }
          }
        }
      }
    }
  }
}
"""

ISSUES_QUERY = """
query($owner: String!, $name: String!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    issues(first: 50, after: $cursor, states: OPEN) {
      pageInfo { hasNextPage endCursor }
      nodes {
        id number title createdAt body
        issueType { name }
        parent { number issueType { name } repository { nameWithOwner } }
        labels(first: 30) { nodes { name } }
        subIssues(first: 100) { nodes { number state issueType { name } repository { nameWithOwner } } }
        subIssuesSummary { total }
        blockedBy(first: 20) { nodes { number state repository { nameWithOwner } } }
      }
    }
  }
}
"""

REPOS_QUERY = """
query($org: String!, $cursor: String) {
  organization(login: $org) {
    repositories(first: 100, after: $cursor, orderBy: {field: NAME, direction: ASC}) {
      pageInfo { hasNextPage endCursor }
      nodes { nameWithOwner hasIssuesEnabled isArchived }
    }
  }
}
"""


def run_gh(args: list[str], attempts: int = 3) -> str:
    """gh, retried twice on failure: GitHub's GraphQL API drops a large query now and then."""
    for attempt in range(1, attempts + 1):
        try:
            return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout
        except subprocess.CalledProcessError as error:
            if attempt == attempts:
                raise
            print(f"::warning::gh failed ({(error.stderr or '').strip()[:200]}), retrying", file=sys.stderr)
            time.sleep(5 * attempt)
    raise AssertionError("unreachable")


def graphql(gh: Gh, query: str, **variables: object) -> dict:
    args = ["api", "graphql", "-f", f"query={query}"]
    for key, value in variables.items():
        if value is None:
            continue
        args += ["-F" if isinstance(value, int) else "-f", f"{key}={value}"]
    return json.loads(gh(args))["data"]


def _pages(gh: Gh, query: str, path: Callable[[dict], dict], **variables: object) -> tuple[list[dict], dict]:
    nodes: list[dict] = []
    cursor = None
    first: dict = {}
    while True:
        data = graphql(gh, query, cursor=cursor, **variables)
        first = first or data
        page = path(data)
        nodes += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            return nodes, first
        cursor = page["pageInfo"]["endCursor"]


def tracked_repos(gh: Gh) -> tuple[str, ...]:
    """The org's repositories with issues turned on and not archived, the ones the token can see. HOME always."""
    nodes, _ = _pages(gh, REPOS_QUERY, lambda d: d["organization"]["repositories"], org=ORG)
    found = {n["nameWithOwner"] for n in nodes if n["hasIssuesEnabled"] and not n["isArchived"]}
    return tuple(sorted(found | {HOME}))


def _handle(node: dict | None) -> Key | None:
    if not node:
        return None
    return (node["repository"]["nameWithOwner"], node["number"])


def _when(text: str | None) -> datetime | None:
    return datetime.fromisoformat(text.replace("Z", "+00:00")) if text else None


def fetch_tree(gh: Gh, repo: str) -> frozenset[str] | None:
    """Every file and folder on a repository's default branch, or None when GitHub cuts the list short or refuses."""
    try:
        data = json.loads(gh(["api", f"repos/{repo}/git/trees/HEAD?recursive=1"]))
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        return None
    if data.get("truncated"):
        return None
    return frozenset(entry["path"] for entry in data.get("tree", []))


def fetch_now_page(gh: Gh) -> str | None:
    try:
        return gh(["api", f"repos/{HOME}/contents/{NOW_PAGE}", "-H", "Accept: application/vnd.github.raw"])
    except subprocess.CalledProcessError:
        return None


def fetch(gh: Gh) -> Snapshot:
    """The project's items and the open issues of every tracked repository, with each repository's tree and
    docs/now.md. A project GitHub refuses is reported, not fatal; a tree or page it refuses skips its rule."""
    repos = tracked_repos(gh)
    trees = {repo: tree for repo in repos if (tree := fetch_tree(gh, repo)) is not None}
    now_page = fetch_now_page(gh)
    issues = []
    for repo in repos:
        owner, name = repo.split("/")
        raw_issues, _ = _pages(gh, ISSUES_QUERY, lambda d: d["repository"]["issues"], owner=owner, name=name)
        issues += [
            Issue(
                node_id=n["id"],
                repo=repo,
                number=n["number"],
                title=n["title"],
                created_at=_when(n["createdAt"]),
                type=(n.get("issueType") or {}).get("name"),
                parent=_handle(n.get("parent")),
                parent_type=((n.get("parent") or {}).get("issueType") or {}).get("name"),
                labels=frozenset(label["name"] for label in n["labels"]["nodes"]),
                body=n.get("body") or "",
                sub_issues=tuple(
                    (_handle(c), c["state"] == "OPEN", (c.get("issueType") or {}).get("name"))
                    for c in n["subIssues"]["nodes"]
                ),
                blocked_by=tuple((_handle(b), b["state"] == "OPEN") for b in n["blockedBy"]["nodes"]),
                sub_issue_total=(n.get("subIssuesSummary") or {}).get("total") or len(n["subIssues"]["nodes"]),
            )
            for n in raw_issues
        ]
    try:
        raw_items, first = _pages(
            gh, ITEMS_QUERY, lambda d: d["organization"]["projectV2"]["items"], org=ORG, number=PROJECT
        )
    except (subprocess.CalledProcessError, KeyError, TypeError) as error:
        detail = getattr(error, "stderr", None) or str(error)
        last = detail.strip().splitlines()[-1] if detail else "error"
        return Snapshot(None, None, [], issues, project_error=last, repos=repos, now_page=now_page, trees=trees)
    project = first["organization"]["projectV2"]
    status = project["field"]
    items = []
    for n in raw_items:
        content = n.get("content") or {}
        if content.get("__typename") not in ("Issue", "PullRequest"):
            continue
        items.append(
            Item(
                item_id=n["id"],
                kind=content["__typename"],
                repo=content["repository"]["nameWithOwner"],
                number=content["number"],
                open=content["state"] == "OPEN",
                status=(n.get("status") or {}).get("name"),
                priority=(n.get("priority") or {}).get("name"),
                rank=(n.get("rank") or {}).get("number"),
                added_at=_when(n.get("createdAt")),
                added_by=(n.get("creator") or {}).get("login", "").removesuffix("[bot]") or None,
            )
        )
    options = {o["name"]: o["id"] for o in status["options"]}
    priority = project.get("priorityField") or {}
    priorities = {o["name"]: o["id"] for o in priority.get("options") or []}
    return Snapshot(
        project["id"],
        (status["id"], options),
        items,
        issues,
        repos=repos,
        priority_field=(priority["id"], priorities) if priority.get("id") else None,
        now_page=now_page,
        trees=trees,
    )


def apply_fixes(gh: Gh, snap: Snapshot, fixes: list[Fix]) -> list[Fix]:
    """Makes each fix; returns the ones GitHub accepted."""
    done = []
    for fix in fixes:
        try:
            field_ = {"status": snap.status_field, "priority": snap.priority_field}.get(fix.action)
            if field_:
                graphql(
                    gh,
                    "mutation($p: ID!, $i: ID!, $f: ID!, $o: String!) { updateProjectV2ItemFieldValue(input: "
                    "{projectId: $p, itemId: $i, fieldId: $f, value: {singleSelectOptionId: $o}}) "
                    "{ clientMutationId } }",
                    p=snap.project_id,
                    i=fix.target,
                    f=field_[0],
                    o=fix.value,
                )
            elif fix.action == "add":
                graphql(
                    gh,
                    "mutation($p: ID!, $c: ID!) { addProjectV2ItemById(input: {projectId: $p, contentId: $c}) "
                    "{ item { id } } }",
                    p=snap.project_id,
                    c=fix.target,
                )
            elif fix.action == "archive":
                graphql(
                    gh,
                    "mutation($p: ID!, $i: ID!) { archiveProjectV2Item(input: {projectId: $p, itemId: $i}) "
                    "{ item { id } } }",
                    p=snap.project_id,
                    i=fix.target,
                )
            else:
                continue
        except subprocess.CalledProcessError as error:
            print(f"::warning::could not fix {fix.text or fix.number} ({fix.action}): {(error.stderr or '').strip()}")
            continue
        done.append(fix)
    return done


def _find_issue(gh: Gh) -> dict | None:
    found = json.loads(
        gh(
            [
                "issue",
                "list",
                "-R",
                HOME,
                "--label",
                LABEL,
                "--state",
                "all",
                "--limit",
                "20",
                "--json",
                "number,state,body,createdAt,id",
            ]
        )
    )
    found.sort(key=lambda i: i["createdAt"])
    opened = [i for i in found if i["state"] == "OPEN"]
    for extra in opened[1:]:
        gh(["issue", "close", str(extra["number"]), "-R", HOME, "--comment", f"Duplicate of #{opened[0]['number']}."])
    return opened[0] if opened else (found[-1] if found else None)


def sync(gh: Gh, report: Report, run_url: str, comment: bool) -> str:
    """Opens, rewrites or closes the pinned issue. Returns what it did, for the run's summary."""
    gh(
        [
            "label",
            "create",
            LABEL,
            "-R",
            HOME,
            "--color",
            "B60205",
            "--force",
            "--description",
            "The Tracking check's own issue: what breaks docs/tracking.md",
        ]
    )
    issue = _find_issue(gh)
    body = render(report, run_url)
    new_print = fingerprint(report.breaches)
    if not report.breaches:
        if issue and issue["state"] == "OPEN":
            gh(
                [
                    "issue",
                    "close",
                    str(issue["number"]),
                    "-R",
                    HOME,
                    "--reason",
                    "completed",
                    "--comment",
                    f"Every open item follows docs/tracking.md again ({run_url}).",
                ]
            )
            return f"closed #{issue['number']}"
        return "nothing to report"
    if issue is None:
        url = gh(["issue", "create", "-R", HOME, "--title", TITLE, "--label", LABEL, "--body", body]).strip()
        number = url.rsplit("/", 1)[-1]
        _pin(gh, number)
        return f"opened #{number}"
    number = str(issue["number"])
    old = issue.get("body") or ""
    last_comment = _marker(old, COMMENTED)
    if issue["state"] != "OPEN":
        gh(["issue", "reopen", number, "-R", HOME])
    if comment and last_comment != new_print:
        gh(
            [
                "issue",
                "comment",
                number,
                "-R",
                HOME,
                "--body",
                f"The list changed: {len(report.breaches)} item(s) need attention. See the description ({run_url}).",
            ]
        )
        last_comment = new_print
    if last_comment:
        body += f"{COMMENTED}{last_comment} -->\n"
    if _marker(old, MARKER) != new_print or _marker(old, COMMENTED) != last_comment or issue["state"] != "OPEN":
        gh(["issue", "edit", number, "-R", HOME, "--body", body])
        _pin(gh, number)
        return f"updated #{number}"
    return f"#{number} unchanged"


def _marker(body: str, marker: str) -> str | None:
    start = body.find(marker)
    if start < 0:
        return None
    return body[start + len(marker) :].split(" -->", 1)[0].strip()


def _pin(gh: Gh, number: str) -> None:
    """Pins the issue unless it already is: GitHub refuses to pin a pinned issue, which gh would retry as a failure."""
    try:
        view = json.loads(gh(["issue", "view", number, "-R", HOME, "--json", "id,isPinned"]))
        if view.get("isPinned"):
            return
        graphql(gh, "mutation($i: ID!) { pinIssue(input: {issueId: $i}) { issue { number } } }", i=view["id"])
    except subprocess.CalledProcessError as error:
        print(f"::warning::could not pin #{number}: {(error.stderr or '').strip()}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check")
    n = sub.add_parser("now")
    n.add_argument("--write", action="store_true", help=f"fill the block of {NOW_PAGE} in the working tree")
    s = sub.add_parser("sync")
    s.add_argument("--run-url", required=True)
    s.add_argument("--comment", action="store_true")
    args = parser.parse_args(argv)

    snap = fetch(run_gh)
    if args.command == "now":
        if snap.project_id is None:
            raise SystemExit(f"The project could not be read: {snap.project_error}")
        plan = board_plan(snap)
        if not args.write:
            print(render_now(plan))
            return 0
        page = now_page_path()
        page.write_text(write_now(page.read_text(), plan))
        print(f"{NOW_PAGE} follows the board")
        return 0
    report = check(snap, datetime.now(UTC))
    if args.command == "check":
        print(
            render(report, "(local)")
            if report.breaches or report.fixes
            else "Every open item follows docs/tracking.md."
        )
        return 0
    report.fixes = apply_fixes(run_gh, snap, report.fixes)
    outcome = sync(run_gh, report, args.run_url, args.comment)
    print(f"{len(report.breaches)} breach(es), {len(report.fixes)} fix(es); {outcome}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
