---
description: Walks a new OktoPlus engineer, or their Claude on its first session, through joining the team, with accounts, access, the local setup and the team's Claude Code setup, and says plainly what they cannot reach yet and who gives it. Use when someone is new, asks how to get started, how to get access, why the plugin or guard does not load, or what they can and cannot do on day one.
when_to_use: A first session in the repository, "I'm new", "how do I get access to X", "set up my machine", the plugin, MCP or guard not loading, or a teammate blocked on an account.
---

# Onboard a teammate

Each fact has one owner. This skill is the order to read them in and the checks to run, from any OktoPlus
repository. Accounts, access and the team are the organisation's and live in platform's docs; the repository's own
`CLAUDE.md` holds its rules and names its setup.

1. **Accounts and access.** [Platform's docs/runbooks/staging.md](https://github.com/oktoplus-ai/platform/blob/main/docs/runbooks/staging.md), "A new engineer
   joins", lists every step and who does it today: the okto-plus.ai mailbox, the GitHub organisation, an OktoPlus
   account, Grafana, Langfuse, Sentry, and Azure only for operators. Follow it in order and tell the person which
   steps wait on someone else.
2. **What waits on someone else.** Read [platform's docs/now.md](https://github.com/oktoplus-ai/platform/blob/main/docs/now.md), "Known and accepted", the same
   staging runbook, "Who has access today", and [platform's CONTRIBUTING.md](https://github.com/oktoplus-ai/platform/blob/main/CONTRIBUTING.md) section 6, and
   tell the person plainly, once, without workarounds, which accounts and rights they do not have yet, who grants
   each, and how to ask (the Access request form). Until they can push, they finish work on a local branch and stop
   before pushing. The design canvas opens only in its owner's session, so they read the boards from platform's
   copy ([docs/design/README.md](https://github.com/oktoplus-ai/platform/blob/main/docs/design/README.md)).
3. **The machine.** The setup the repository's `CLAUDE.md` names (in platform, [docs/development.md](https://github.com/oktoplus-ai/platform/blob/main/docs/development.md),
   Prerequisites, then the app sections for the apps the person works on). Run one part's checks end to end before
   the first change.
4. **The Claude setup.** oktoplus-ai/agents' README, "Set it up on your machine": Claude Code, a `python3` of 3.9
   or later on `PATH`, start at the repository root and accept the folder trust dialog. Nothing is installed by
   hand: the repository carries the plugins and its Claude settings load them. In platform, approve the `sentry` MCP
   server if they have a Sentry sign-in. Check it worked: `/oktoplus:` lists the skills, and the session starts with
   "OktoPlus team context". If the session says the plugin runs from another checkout, or a guard message says it
   could not run, the README's same section is the fix. Never add the `oktoplus` marketplace a second way.
5. **How we work.** The repository's `CLAUDE.md` is the rules and names where work is tracked and the path from
   branch to merge; the tracking rules are [platform's docs/tracking.md](https://github.com/oktoplus-ai/platform/blob/main/docs/tracking.md) in every repository.
   Commits carry the person's own git identity, so check `git config user.name` and `user.email` are theirs before
   the first commit. If either is unset or wrong, the person sets it in their own terminal; the guard refuses any
   change to git identity from a session.

Then hand over to the skill for the work itself: in platform `web-feature`, `build-endpoint` or `assistant-feature`
from `oktoplus-platform`, and `ship-pr` to finish in any repository.
