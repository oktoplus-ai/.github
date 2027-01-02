---
description: Commits, opens and merges your own OktoPlus pull request the way the team ships work, with the checks run, the reviewer agents asked, the issue linked, no AI attribution and the merge done once every check is green. Use when asked to commit, push, open, describe or merge your own pull request in any OktoPlus repository. Reviewing someone else's pull request is oktoplus:review-pr.
when_to_use: Committing, pushing, opening or merging a pull request, or when work on a branch is ready to ship.
---

# Ship a pull request

`CONTRIBUTING.md` owns the shipping rules (sections 4 to 6), `docs/tracking.md` the issue link and
`docs/design/README.md` the Screens line. This is the order to follow them in.

1. **One task, one branch.** Branch off the latest `main` as `<type>/<short-description>`. Independent branches,
   never a stack. Keep the change inside one issue.
2. **Run the checks** of every app the change touches, as `docs/development.md` lists them, and report the real
   counts. A failing check is fixed or reported, never skipped, deleted or weakened.
3. **Check the contract** in platform when the change touches an endpoint or the socket: run
   `python3 contracts/scripts/contract_diff.py <backend|assistant> <exported openapi.json>`.
4. **Get the review `CONTRIBUTING.md` section 5 asks for.** Ask every reviewer agent whose description covers the
   change (the plugin's `agents/`: architecture, security, contract and copy). Fix what they find, then name each
   reviewer and its result in the description; the template's high-risk box is ticked only then. GitHub asks the
   code owner for every path `.github/CODEOWNERS` lists.
5. **Identity.** Commits and pull requests carry the git identity of the person whose session this is, as their
   git config sets it. Never change it, never commit as someone else, and never add AI attribution: no
   `Co-Authored-By` for an AI, no "Generated with" line, no session link, in commits, titles, descriptions, branch
   names or message files. The plugin's guard refuses these before a push, and CI's authorship job checks every
   commit, title, description and branch name again on the server.
6. **Message.** Conventional Commits with the app as scope (`feat(backend): ...`, `fix(frontend): ...`,
   `docs: ...`), and a breaking API change as `feat(backend)!:`. The title says the outcome in plain words.
7. **Description.** Fill `.github/pull_request_template.md`. Lead with the decision; short sentences; no em dashes.
   Link the issue the way `docs/tracking.md` says (CI's issue-link job checks it) and write the `Screens:` line the
   way `docs/design/README.md` says. Name the contract
   operation ids, migrations, configuration changes, the check results, the reviewers, and the ADR it follows or
   proposes. Any diagram is a ```mermaid block or D2, never ASCII art.
8. **Follow-ups become issues.** Anything you found and did not fix is filed now as an issue under its epic, with
   the `write-issue` skill, and linked from the description. Only a blocker interrupts the current work.
9. **Merge it yourself once every check is green**, as `CONTRIBUTING.md` section 6 says. Wait until every check on
   the pull request has finished, not only `ci-ok`. Then squash-merge pinned to the commit the checks ran on:
   `gh pr merge <n> --squash --match-head-commit <head sha>`. If the branch is behind, update it
   (`gh pr update-branch <n>`), wait for the checks again and retry. Dependabot pull requests are merged the same
   way. Never merge red or pending, never `--admin`, never `--no-verify`, never force-push a shared branch. Nobody
   waits for a person to merge a green pull request. A red check is the `fix-red-ci` skill's job.

   If you cannot push or merge (`gh api repos/oktoplus-ai/platform --jq .permissions.push` prints anything but
   `true`), stop on your local branch with every check run and the work committed as yourself. Push nothing, open
   an [Access request](https://github.com/oktoplus-ai/platform/issues/new?template=access-request.yml),
   and say in your report that the work waits on access. Never push with someone else's credentials or through a fork.
10. **After the merge**, confirm the Deploy workflow for that commit went green when the change ships to staging,
    and bring the docs up to date with the `docs-upkeep` skill.
