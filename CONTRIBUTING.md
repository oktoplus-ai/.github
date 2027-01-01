# Contributing

Our repositories are private and only members of the organization contribute to them. To report a vulnerability, see
[`SECURITY.md`](SECURITY.md). For anything else, see [`SUPPORT.md`](SUPPORT.md). Everyone follows the [code of conduct](CODE_OF_CONDUCT.md). The rest of
this page is for members.

Each repository has its own `CLAUDE.md` with the rules for its code, and many have their own `CONTRIBUTING.md`.
Read those first. These are the rules that apply everywhere.

Every change reaches `main` through a pull request. The pull request is merged with squash only, and only after
every check has finished green. Nobody pushes to `main` directly.

Branch off an up-to-date `main` with a short name, one piece of work per branch. Commits follow Conventional
Commits with the app as scope, for example `fix(frontend): keep the draft when the network drops`. Commits and pull
requests carry the author's own name and never an AI attribution or co-author trailer.

Every change ships with its tests. Never skip, delete or weaken a test, a lint rule, a type check or a security
check to get a green result.

Diagrams are Mermaid or D2, never ASCII art.

Use synthetic data only. Never commit `.env` files, keys, tokens or real personal data.

Work is planned on the [project board](https://github.com/orgs/oktoplus-ai/projects/1). Link the issue a pull
request closes with `Closes #N`.
