<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-reverse.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/logo.svg">
    <img alt="OktoPlus" src="assets/logo.svg" width="220">
  </picture>
</p>

<p align="center"><b>OktoPlus turns the energy bills African businesses already pay into financing for solar equipment.</b><br>This repository holds the organization's public profile and the defaults every repository inherits.</p>

<p align="center">
  <a href="https://okto-plus.ai"><b>Website</b></a>
  &nbsp;&middot;&nbsp;
  <a href="SECURITY.md"><b>Security</b></a>
  &nbsp;&middot;&nbsp;
  <a href="SUPPORT.md"><b>Support</b></a>
  &nbsp;&middot;&nbsp;
  <a href="mailto:hello@okto-plus.ai"><b>Contact</b></a>
</p>

A repository that has its own file of the same name uses its own. The files here apply only where none exists.

| File | What it does |
| :--- | :--- |
| [`profile/README.md`](profile/README.md) | The public page of the organization |
| [`SECURITY.md`](SECURITY.md) | How to report a vulnerability |
| [`SUPPORT.md`](SUPPORT.md) | Where to ask a question or report a problem |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | How a change reaches `main` |
| [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) | How we treat each other, and how to report a problem |
| [`.github/pull_request_template.md`](.github/pull_request_template.md) | The default pull request description |
| [`.github/ISSUE_TEMPLATE/`](.github/ISSUE_TEMPLATE/) | The default issue forms |
| [`CLAUDE.md`](CLAUDE.md) | The rules for working in this repository |

## Checks every repository runs

The checks themselves live in [oktoplus-ai/agents](https://github.com/oktoplus-ai/agents) and ship in its releases.
This repository carries the current release in [`vendor/agents/`](vendor/agents/), like every OktoPlus repository,
and its workflows run the checks from that copy on `main`.

| Workflow | What it holds | How it runs |
| :--- | :--- | :--- |
| [`org-pull-request.yml`](.github/workflows/org-pull-request.yml) | Every commit is a teammate's own with no AI attribution, the pull request names its issue, no file names a replaced design or states a retired rule, the Tracking caller matches every repository's, and the repository carries this release unchanged | Required on every pull request of every repository by the organisation's ruleset, from this repository's `main`. No pull request can change or skip it (it arrives in the next pull request, once this copy is on `main`) |
| [`attribution.yml`](.github/workflows/attribution.yml) | No issue, comment, review or release credits an AI | Called by each repository's workflow on those events |
| [`tracking.yml`](.github/workflows/tracking.yml) | The plan follows platform's `docs/tracking.md`, on the repository's own issue events | Called by each repository's workflow on issue events and `workflow_dispatch`, passing the tracking app's key by name |

A new repository is covered by the required workflow from its first pull request, and adds the two callers on day
one. [`ci.yml`](.github/workflows/ci.yml) runs actionlint on every workflow here.

[`.github/CODEOWNERS`](.github/CODEOWNERS) is not inherited. It names who reviews a change to this repository.

<br>

<p align="center"><sub>Proprietary. Copyright &copy; 2027 Carabane Partners SAS. All rights reserved. See <a href="LICENSE">LICENSE</a>.</sub></p>
