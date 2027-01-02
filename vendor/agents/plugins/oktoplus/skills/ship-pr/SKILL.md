---
description: Commits, opens and merges your own OktoPlus pull request the way the team ships work, with the checks run, the reviewer agents asked, the issue linked, no AI attribution and the merge done once every check is green. Use when asked to commit, push, open, describe or merge your own pull request in any OktoPlus repository. Reviewing someone else's pull request is oktoplus:review-pr.
when_to_use: Committing, pushing, opening or merging a pull request, or when work on a branch is ready to ship.
---

# Ship a pull request

The repository's `CLAUDE.md` names its checks, its commit scopes and where its shipping rules live. The rules that
hold in every repository are [platform's CONTRIBUTING.md](https://github.com/oktoplus-ai/platform/blob/main/CONTRIBUTING.md), sections 4 to 6, and the issue link is
[platform's docs/tracking.md](https://github.com/oktoplus-ai/platform/blob/main/docs/tracking.md), "The pull request check". This is the order to follow them in.

1. **One task, one branch.** Branch off the latest `main` as `<type>/<short-description>`. Independent branches,
   never a stack. Keep the change inside one issue.
2. **Run the checks** of every part the change touches, as the repository's `CLAUDE.md` lists them or names the doc
   that does, and report the real counts. A failing check is fixed or reported, never skipped, deleted or weakened.
   In platform, a change to an endpoint or the socket also runs the contract check the
   `oktoplus-platform:contracts` skill gives.
3. **Get the review the shipping rules ask for.** Ask every reviewer agent whose description covers the change:
   this plugin's security and copy reviewers in every repository, and in platform the `oktoplus-platform`
   architecture and contract reviewers too. Fix what they find, then name each reviewer and its result in the
   description; a high-risk box in the template is ticked only then. GitHub asks the code owner for every path
   `.github/CODEOWNERS` lists.
4. **Identity.** Commits and pull requests carry the git identity of the person whose session this is, as their
   git config sets it. Never change it, never commit as someone else, and never add AI attribution: no
   `Co-Authored-By` for an AI, no "Generated with" line, no session link, in commits, titles, descriptions, branch
   names or message files. The plugin's guard refuses these before a push, and CI's authorship job checks every
   commit, title, description and branch name again on the server.
5. **Message.** Conventional Commits with a scope the repository's `CLAUDE.md` names (`feat(backend): ...`,
   `fix(site): ...`, `docs: ...`), and a breaking API change as `feat(backend)!:`. The title says the outcome in
   plain words.
6. **Description.** Fill the repository's pull request template, its own or the organisation's default. Lead with
   the decision; short sentences; no em dashes. Link the issue the way the tracking rules say (CI's issue-link job
   checks it). Where the template asks for a `Screens:` line, write it the way
   [platform's docs/design/README.md](https://github.com/oktoplus-ai/platform/blob/main/docs/design/README.md) says. Name the contract operation ids, migrations,
   configuration changes, the check results, the reviewers, and the ADR it follows or proposes. Any diagram is a
   ```mermaid block or D2, never ASCII art.
7. **Follow-ups become issues.** Anything you found and did not fix is filed now as an issue under its epic, with
   the `write-issue` skill, and linked from the description. Only a blocker interrupts the current work.
8. **Merge it yourself once every check is green**, as the shipping rules' section 6 says. Wait until every check
   on the pull request has finished, not only `ci-ok`. Then squash-merge pinned to the commit the checks ran on:
   `gh pr merge <n> --squash --match-head-commit <head sha>`. If the branch is behind, update it
   (`gh pr update-branch <n>`), wait for the checks again and retry. Dependabot pull requests are merged the same
   way. An agents bump from the release app already has auto-merge on and merges itself once green; do not merge it
   by hand. If it is behind, update its branch and let it merge. Never merge red or pending, never `--admin`, never `--no-verify`, never force-push a shared branch. Nobody
   waits for a person to merge a green pull request. A red check is the `fix-red-ci` skill's job.

   If you cannot push or merge in this repository (`gh api repos/{owner}/{repo} --jq .permissions.push`, which
   gh fills in with the current repository, prints anything but `true`), stop on your local branch with every check
   run and the work committed as yourself. Push nothing, open an
   [Access request](https://github.com/oktoplus-ai/platform/issues/new?template=access-request.yml), the one way to
   ask for access to any OktoPlus repository, and say in your report that the work waits on access. Never push with
   someone else's credentials or through a fork.
9. **After the merge**, when the repository deploys from `main` (its `CLAUDE.md` says how), confirm the deploy run
   for that commit went green, and bring the docs up to date with the `docs-upkeep` skill.
