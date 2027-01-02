---
description: Writes an OktoPlus GitHub issue or epic in the team's shape, files it with the right type and parent epic, and links its design boards and contract. Use when asked to file, open or write an issue, an epic, a bug or a decision, and for every finding or follow-up discovered during work.
when_to_use: Filing an issue, epic, bug or decision in any OktoPlus repository, or turning a finding from testing or review into tracked work.
---

# Write an issue or an epic

Every repository's issues follow one plan, the organisation's project, and its rules are
[platform's docs/tracking.md](https://github.com/oktoplus-ai/platform/blob/main/docs/tracking.md): types, fields, labels, the filing rule and the rules CI and the
board depend on. The repository's `CLAUDE.md` says how they apply there, for instance under which standing epic its
issues sit. Use the repository's issue form for the type, its own or the organisation's default, and its headings.
This skill adds the shape that makes an issue easy to pick up.

## Where it goes

File the issue in the repository the work is in. oktoplus-ai/.github and oktoplus-ai/.github-private have issues
turned off, so their work is filed in oktoplus-ai/platform. A finding about another repository goes to that one.

## Every issue

- **The title is the outcome**, in plain words, as a person would say it: "The companion feels instant and shows
  its work", not "Latency improvements".
- **Lead with what changes for the person**, then the evidence with figures and links, then what done means.
  Short sentences, prose, no em dashes.
- **Link, don't copy.** Name the design boards by code with the canvas link, the contract operation it adds or
  changes (or "none"), the ADR it follows, and the issues it depends on.
- **Never invent** a business fact, a partner, a bank format or a figure. An unknown is a Decision issue or an
  open question where the repository's `CLAUDE.md` keeps them.
- **Type, parent, Priority and labels** follow the filing rule: read it before filing. A sub-issue is a real GitHub
  sub-issue; "Part of #N" in the body is not a link.

## An epic

Copy the shape of the model epic the filing rule names (`gh issue view <n> -R oktoplus-ai/platform`):

1. The outcome, in the words of the person who gets it, and who decided it and when.
2. The evidence: what is wrong today, measured, with the issues and runs that show it.
3. The targets, each one checkable.
4. The constraints and guardrails the work must keep.
5. "The order", a numbered list of its sub-issues, one sentence each, one pull request or design deliverable at a
   time.
6. "Done means", a check someone can run.

## Filing

Draft the body in a file and file it in one step, with its type and epic, from a checkout of the repository it goes
to or with `-R <owner>/<repository>`:

```bash
gh issue create --title "<outcome>" --body-file <file> --type Task --parent <epic>
gh project item-edit 1 --owner oktoplus-ai --url <issue url> --field Priority --value "<the epic's priority>"
```

New issues join the project on their own; setting the Priority is part of filing, so the Untriaged view stays
empty. The pull request that does the work names the issue (`Closes #N`), which CI's issue-link job checks. Show the
person the title and the first paragraph when they asked for the issue; file findings you discovered yourself
without asking, and name them in your report.
