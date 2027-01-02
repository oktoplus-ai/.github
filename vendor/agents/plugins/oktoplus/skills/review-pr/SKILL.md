---
description: Reviews someone else's OktoPlus pull request against the invariants, the contracts, the design boards, the copy rules and the Definition of Done, with the plugin's reviewer agents, and writes the review in plain words. Use when asked to review, check or approve a teammate's or Dependabot's pull request, or to look over a diff that is not your own.
when_to_use: '"Review PR #N", "is this pull request good to merge", a code-owner review request, or a second pair of eyes on a teammate''s change.'
---

# Review a pull request

[Platform's CONTRIBUTING.md](https://github.com/oktoplus-ai/platform/blob/main/CONTRIBUTING.md) section 5 says which changes need a review, and
[platform's docs/definition-of-done.md](https://github.com/oktoplus-ai/platform/blob/main/docs/definition-of-done.md) says what done means, in every OktoPlus
repository; the repository's `CLAUDE.md` adds its own rules. A review checks the change against them and names every
finding with its file and line.

1. **Read the whole thing first.** `gh pr view <n>` for the description, its issue and its `Screens:` line where
   the template has one, then `gh pr diff <n>`. Read the issue's "Done means". Check the branch out only if you
   need to run something.
2. **Ask every reviewer agent whose description covers the diff**: this plugin's security and copy reviewers, and
   in platform the `oktoplus-platform` architecture and contract reviewers. Give each the pull request number and
   the diff, not your own conclusion, and weigh what comes back before passing it on.
3. **Check what agents do not**, against the Definition of Done: the tests the repository's `CLAUDE.md` asks for
   ship with the change; a screen matches its validated board (in platform, its copy under docs/design); a change
   across platform's apps updated the contract first; no check was skipped or weakened; the docs it makes wrong are
   updated; follow-ups are filed as issues.
4. **Write the review in plain words.** Lead with the verdict: approve, or what must change before it merges.
   Then each finding, most serious first, with file:line and the rule it breaks (an invariant, an ADR, a doc).
   Separate what blocks from what is a suggestion. Never post under someone's name what they did not ask for;
   show the person the review before it goes on GitHub.
5. **Merging is the shipper's step, not the reviewer's.** The same CONTRIBUTING.md, section 6, says who merges,
   Dependabot's pull requests included. For a Dependabot pull request, the review reads the release notes for
   breaking changes.
