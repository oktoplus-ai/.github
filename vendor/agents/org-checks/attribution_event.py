"""Whether an issue, a comment, a review, a release or an edited pull request description carries AI attribution.

Root CLAUDE.md forbids AI attribution in everything published under a person's name, not only in commits. The
plugin's guard stops it on a teammate's machine when the text goes through the shell; authorship.py holds it on the
server for a pull request's commits, title and description when CI runs. This closes the rest: it runs on the
events GitHub sends when someone writes on the repository (the `Attribution` workflow) and reads the text GitHub
put in the event, so it needs no token and no API call.

It checks the words a person wrote: an issue's title and body, a comment on an issue or a pull request, a
review and a review comment, a release's name and notes, and a pull request's title and description when they are edited
(CI reads them when it runs, but does not rerun on an edit). Text written by a bot account is left alone, since it
is not published under a person's name.

The patterns are the guard's own (attribution, which reads the text after folding look-alike letters, accents and
invisible characters), imported from the plugin, so the hook, CI and this check never disagree.

    python3 vendor/agents/org-checks/attribution_event.py <event name> <event.json>   # exit 0 passes, 1 not

Standard library only. Tested beside it (test_attribution_event.py).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from annotations import error as annotate
from authorship import guard  # the guard, loaded from the plugin the same way authorship.py does

# For each event, the object that holds the text and the fields a person wrote in it.
FIELDS: dict[str, tuple[str, tuple[str, ...]]] = {
    "issues": ("issue", ("title", "body")),
    "issue_comment": ("comment", ("body",)),
    "pull_request": ("pull_request", ("title", "body")),
    "pull_request_target": ("pull_request", ("title", "body")),
    "pull_request_review": ("review", ("body",)),
    "pull_request_review_comment": ("comment", ("body",)),
    "release": ("release", ("name", "body")),
    "discussion": ("discussion", ("title", "body")),
    "discussion_comment": ("comment", ("body",)),
}
NAMES = {"title": "The title", "body": "The text", "name": "The name"}


def is_bot(user: object) -> bool:
    user = user if isinstance(user, dict) else {}
    return user.get("type") == "Bot" or str(user.get("login") or "").endswith("[bot]")


def problems(event_name: str, event: dict) -> list[str]:
    if event_name not in FIELDS:
        return []
    key, fields = FIELDS[event_name]
    item = event.get(key) or {}
    if not isinstance(item, dict):
        return []
    author = item.get("user") or item.get("author")
    if is_bot(author) and is_bot(event.get("sender")):
        return []
    found = []
    where = item.get("html_url") or event_name
    for field in fields:
        text = str(item.get(field) or "")
        match = guard.attribution(text)
        if match:
            found.append(f"{NAMES[field]} of {where} carries AI attribution ({match.group(0).strip()[:60]!r}).")
        elif key == "pull_request":
            # A pull request's title and description become the squash commit, so a mention of an AI is held for
            # its author to confirm, as the authorship job does (guard.unconfirmed_mention).
            mention = guard.unconfirmed_mention(text, str(item.get("body") or ""))
            if mention:
                found.append(f"{NAMES[field]} of {where} " + guard.MENTION_REASON.format(what=mention.group(0).strip()))
    return found


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: attribution_event.py <event name> <event.json>", file=sys.stderr)
        return 2
    event = json.loads(Path(argv[2]).read_text())
    found = problems(argv[1], event if isinstance(event, dict) else {})
    for p in found:
        print(annotate(p))
    if found:
        print(
            "Nothing published under a person's name credits an AI (CLAUDE.md). Edit the text to remove the "
            "credit; the edit reruns this check."
        )
        return 1
    print("Nothing here credits an AI.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
