---
description: Leads the first minutes of an OktoPlus incident, staging down or broken for the people using it, or a secret, key or token that leaked into git, a log, a chat or a screenshot. Says what to do in order, which runbook owns each step, how a leaked secret is rotated through GitHub Actions, and who to tell. Use when staging is down or answers errors, sign-in is broken, alerts are storming, or someone says they committed, pasted, logged or exposed a token, key or password.
when_to_use: '"staging is down", "app.okto-plus.ai answers 502", "nobody can sign in", "I committed a key", "I pasted a token in the chat", "a secret leaked", an alert storm, or any outage people are living through now. A failed deploy or one alert with no outage is oktoplus-platform:operate-staging; the write-up afterwards is oktoplus:write-postmortem.'
---

# Handle an incident

This skill is the order of the first minutes, from any OktoPlus repository. Staging and its secrets are platform's,
so its runbooks own the steps: read the section you need there and never act from memory.
[docs/runbooks/incidents.md](https://github.com/oktoplus-ai/platform/blob/main/docs/runbooks/incidents.md) for staging,
[docs/runbooks/staging.md](https://github.com/oktoplus-ai/platform/blob/main/docs/runbooks/staging.md), "Secrets", for how each secret is rotated, and
[SECURITY.md](https://github.com/oktoplus-ai/platform/blob/main/SECURITY.md), "If a secret leaks". In platform they are the same files in the checkout. A secret of
another repository, such as the site's Cloudflare token, is rotated the way that repository's `CLAUDE.md` says.

## Rules that never bend

- Never paste, print, echo, quote or ask for the secret, not even to check which one it is. Name it by its Key
  Vault or GitHub name and say where it appeared: the file and commit, the log line, the channel.
- Only GitHub Actions change cloud resources. Never run `az`, `kubectl`, `helm`, `terraform apply` or `wrangler`
  from a session, and never connect to a database.
- Rotate first, clean up after. A secret that reached git, a log, a screenshot or a chat is compromised, even once
  the commit is gone. Rewriting history never replaces a rotation.
- Rollback, Reset staging and Terraform unlock run only when a person asks for that action by name.

## Staging is down or broken

1. **Say it now.** Tell the owner of the platform and security ([docs/team.md](https://github.com/oktoplus-ai/platform/blob/main/docs/team.md)), who holds the
   keys (the staging runbook, "Who has access today"): the symptom, the time in UTC and what you saw. Do not wait
   for an alert; an outage at the ingress fires none.
2. **Take the first look** that the incidents runbook lists: Grafana's overview, the last Deploy run, Sentry.
3. **Follow the matching section** of that page (the site is down, sign-in, a failed deploy, a certificate, the
   database, an alert storm, the model provider). Its "Find the cause" steps need read access only.
4. **Act, or hand over.** A "Do" step that runs a workflow needs write access to platform. Without it, give the key
   holder what you found and the exact step. Fix forward in a pull request unless a rollback is faster and safe; the
   page says when a rollback makes things worse.
5. **Confirm from outside** the way the page says once staging answers, and tell the same people it is back.
6. **Write it up the same day** with `oktoplus:write-postmortem`.

## A secret or token leaked

1. **Stop it spreading.** No commit on top of it, no forwarding the file or the log. Hide what you can edit, such
   as your own message or an open pull request, knowing that hiding it does not make it safe.
2. **Tell the platform owner at once, privately**, as the security policy says: which secret by name, where it
   appeared and since when. Never in an issue, a pull request, a commit or a team channel.
3. **Rotate it** the way its row in the staging runbook, "Secrets", says. A secret Terraform made gets its
   `*_version` bumped in a reviewed pull request; platform's `Infra` workflow writes the new value on merge and the
   next `Deploy` rolls the pods onto it. A vendor key is made again at the vendor and written as a new Key Vault
   version by its holder, then `Deploy` runs by hand with no `services`, and the old key is revoked only once that
   run is green. Who holds each vendor account and Key Vault write is in the staging runbook, "Who has access
   today"; without that access, your part is steps 1 and 2 and the rotation pull request.
4. **A credential of your own** (your GitHub, Claude or Sentry token): revoke it yourself in that service's
   settings now, make a new one, then tell the platform owner.
5. **Afterwards**, check where else it went (CI logs, Sentry, Langfuse), and record it with
   `oktoplus:write-postmortem`. Clean git history only after the rotation, and only with the platform owner.

Report what you did, with the run links and what still waits on someone, in a few lines.
