"""The bots whose own pull requests the organisation checks exempt, each matched by login and GitHub user id.

A login is a name. Matching the user id as well means an app that is deleted and re-created, or another account that
takes a freed name, never inherits an exemption. Two bots, and only these:

1. Dependabot, whose dependency bumps are the whole story (docs/tracking.md).
2. The release app, `OktoPlus releases`, whose bump pull requests move a repository's vendor/agents/ to a new
   oktoplus-ai/agents release (infra/github/README.md, "The release app"). App 6505976, slug oktoplus-releases.

An entry with no user id would match nothing, so a bot is never exempt by name alone.

Whoever merges treats both the same way: merged once every check is green (CLAUDE.md).

Standard library only. Used by authorship.py and issue_link.py; tested beside them.
"""

from __future__ import annotations

from typing import NamedTuple


class Bot(NamedTuple):
    login: str
    user_id: int | None
    what: str


DEPENDABOT = Bot("dependabot[bot]", 49699333, "Dependabot's pull request")
RELEASE_APP = Bot("oktoplus-releases[bot]", 376637997, "The release app's bump pull request")
EXEMPT: tuple[Bot, ...] = (DEPENDABOT, RELEASE_APP)


def exempt_bot(user: object) -> Bot | None:
    """The exempt bot this GitHub user is, by both login and id, or None."""
    if not isinstance(user, dict):
        return None
    login, user_id = user.get("login"), user.get("id")
    for bot in EXEMPT:
        if bot.user_id is not None and login == bot.login and type(user_id) is int and user_id == bot.user_id:
            return bot
    return None
