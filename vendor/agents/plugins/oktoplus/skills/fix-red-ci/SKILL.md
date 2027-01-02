---
description: Finds why CI is red on an OktoPlus pull request or on main and fixes the cause, reading ci-ok, the failed CI job's log, flaky and quarantined tests, and the pull request checks (issue link, Screens, authorship). Use when CI, ci-ok, a pull request's check or the nightly CI run failed, or a pull request cannot merge because a check is red. Never for the Deploy or Rollback workflow or anything else that runs against staging, even right after a merge: a failed deploy is operations, not CI.
when_to_use: A red or failing CI check on a pull request or on main, "why is CI failing", a ci-nightly issue, a flaky test, or ci-ok failing while every job looks green. Not a failed Deploy or Rollback run, and not "staging is down".
---

# Fix red CI

The repository's `CLAUDE.md` names how its CI runs, what each job checks and the commands to run them locally (in
platform, [docs/development.md](https://github.com/oktoplus-ai/platform/blob/main/docs/development.md), section CI). This is the order to work a red run.

1. **Find the job that failed.** `gh pr checks <n>`, then `gh run view <run id> --log-failed`. `ci-ok` is only the
   sum: when it is red, the real failure is the job it names. A job that should have run but was skipped also
   fails `ci-ok`; that is the workflow's own path filter in `.github/workflows/ci.yml`, not the app.
2. **Reproduce it locally** with the repository's own commands. Fix the cause in the code or the test. Never skip,
   delete, weaken or retry a check to get green, and never merge red or pending.
3. **The organisation's pull request checks read the description and the commits**, live, in every repository.
   Each job's failure message says what it wants, and its owner says the rule: the issue link in
   [platform's docs/tracking.md](https://github.com/oktoplus-ai/platform/blob/main/docs/tracking.md), the `Screens:` line in
   [platform's docs/design/README.md](https://github.com/oktoplus-ai/platform/blob/main/docs/design/README.md), authorship and attribution in
   [platform's CONTRIBUTING.md](https://github.com/oktoplus-ai/platform/blob/main/CONTRIBUTING.md). Fix the description or the commits
   (`git commit --amend --reset-author` or a reword, then push), then re-run the failed job:
   `gh run rerun <run id> --failed`.
4. **A flaky test** (failed, then passed on retry) has its own `flaky` issue. In platform,
   [docs/development.md](https://github.com/oktoplus-ai/platform/blob/main/docs/development.md), "Flaky tests and quarantine", says how to fix it and when
   quarantine is allowed. Quarantine has an owner, an issue and an expiry; it is not a way to go green.
5. **Red on main or the nightly run** opens or comments on a `ci-nightly` issue. It comes first: fix it in its own
   pull request, or if a merged pull request caused it, say so on that pull request and fix it forward.
6. **A failure you cannot fix in this change** becomes an issue under its epic (`write-issue`), linked from the
   pull request. Only a blocker stops the current work.

A repository's deploy workflows (platform's Deploy, Images and Infra, marketing's deploy to Pages) are not CI and
have their own checks; a failed deploy to staging is the `oktoplus-platform:operate-staging` skill's job.
