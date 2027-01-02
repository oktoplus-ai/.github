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

## Checks every repository runs

Every OktoPlus repository calls these reusable workflows from its own workflows, pinned to a commit of this
repository, so one reviewed version of each check holds everywhere. Each runs platform's
`.github/actions/org-checks` at the commit it pins, which brings the check, the guard's patterns and the shared copy
rules from one commit of platform.

| Workflow | What it holds | Called from |
| :--- | :--- | :--- |
| [`pull-request-checks.yml`](.github/workflows/pull-request-checks.yml) | Every commit is a teammate's own with no AI attribution, the pull request names its issue, no file names a replaced design or states a retired rule, and the Tracking caller matches every repository's | The repository's CI, summed up in its `ci-ok` |
| [`attribution.yml`](.github/workflows/attribution.yml) | No issue, comment, review or release credits an AI | A workflow on those events |
| [`shared-rules.yml`](.github/workflows/shared-rules.yml) | The shared client copy rules, as an output the repository's copy check reads | The repository's CI |
| [`tracking.yml`](.github/workflows/tracking.yml) | The plan follows platform's `docs/tracking.md`, on the repository's own issue events | A workflow on issue events and `workflow_dispatch` that passes the tracking app's key by name |

A new repository adds the callers on day one. To change a check, change it in platform, then move the pin here, then
move each repository's pin to this repository's new commit. [`ci.yml`](.github/workflows/ci.yml) runs actionlint on
every workflow here, and the two organisation checks that apply to a repository with issues off: authorship and
stale terms. This repository is covered like every other.

[`.github/CODEOWNERS`](.github/CODEOWNERS) is not inherited. It names who reviews a change to this repository.

<br>

<p align="center"><sub>Proprietary. Copyright &copy; 2027 Carabane Partners SAS. All rights reserved. See <a href="LICENSE">LICENSE</a>.</sub></p>
