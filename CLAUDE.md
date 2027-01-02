# CLAUDE.md: oktoplus-ai/.github

Rules for everyone working in this repository, people and coding agents alike, from any account. This repository is
public. It holds the organisation's public profile, the defaults every repository inherits, and the workflows every
repository runs: the organisation's required pull request checks, Attribution and Tracking. A change here reaches
every repository the moment it merges. What holds in every OktoPlus repository (identity and attribution, merging,
secrets, who decides, how work is tracked, when work is done) is written once in platform's
[root `CLAUDE.md`](https://github.com/oktoplus-ai/platform/blob/main/CLAUDE.md) and its docs, and this file links
there instead of repeating it. [`README.md`](README.md) is this repository's map.

## What this is

| Path | What it holds |
| --- | --- |
| `profile/README.md` | The organisation's public page |
| `SECURITY.md`, `SUPPORT.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `.github/ISSUE_TEMPLATE/`, `.github/pull_request_template.md` | The defaults a repository without its own file inherits |
| `.github/workflows/org-pull-request.yml` | The organisation's required workflow. The ruleset "Organisation checks" (platform's infra/github) runs it from this repository's `main` on every pull request of every repository |
| `.github/workflows/attribution.yml`, `.github/workflows/tracking.yml` | The reusable workflows each repository calls on its issue and comment events |
| `vendor/agents/` | The oktoplus-ai/agents release, as every repository carries it. The checks above run from it, and Claude Code loads its guard and the `oktoplus` plugin here |

## Rules for this repository

- Everything here is public. Never put an internal URL, a private repository's detail, a name of a person outside the
  public profile, or anything from a private document in it.
- The checks live in oktoplus-ai/agents (`org-checks/`), never here. This repository only runs the release it
  carries. A change of a check is a pull request in agents; the next release bumps this repository first, then every
  other one.
- Never edit `vendor/agents/` by hand. Only the release app's signed bump may change it, and the organisation check
  refuses anything else here (agents' README, "Release and roll back").
- A workflow change here changes what every repository must pass. It needs an issue in platform, a test run in a
  pull request of another repository when it changes a check's behaviour, and the `oktoplus:security-reviewer`
  agent's review. Every action is pinned to a full commit SHA.
- Issues are off here. File work in [platform](https://github.com/oktoplus-ai/platform/issues), under the epic that
  fits, and name it in the pull request with `Refs oktoplus-ai/platform#N`.

## Validating changes

CI runs actionlint, with shellcheck on every `run:` step, and refuses an action not pinned to a commit. Run
`actionlint` before you push. The organisation's required workflow runs on this repository's own pull requests like
everywhere else, from `main`, so a pull request here never judges itself with its own version of it.

## Security

Never read, print or write a secret, a key or a token. Only GitHub Actions changes GitHub settings. How to report a
vulnerability: [`SECURITY.md`](SECURITY.md).
