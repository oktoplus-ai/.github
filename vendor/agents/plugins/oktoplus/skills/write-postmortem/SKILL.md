---
description: Writes the postmortem of an OktoPlus staging incident as a GitHub issue in the team's shape, with the timeline in UTC, the cause traced to the change that made it, why it lasted, and the follow-ups filed as issues. Use after an outage, a broken deploy, a failed sign-in or any incident, when asked for a postmortem, incident review, retro or write-up.
when_to_use: An incident is over and needs writing up, "write the postmortem", "what happened on staging", or an incident's follow-ups need filing.
---

# Write a postmortem

Staging is platform's, so a staging incident's postmortem is an issue in oktoplus-ai/platform, whatever repository
the session is in. platform#1155 is the model (`gh issue view 1155 -R oktoplus-ai/platform`): the staging outage of
1 January 2027. Copy its shape, and use platform's postmortem issue form if it has one.
[Platform's docs/runbooks/incidents.md](https://github.com/oktoplus-ai/platform/blob/main/docs/runbooks/incidents.md) says how to handle the incident itself; this
skill starts once it is over. An incident of another repository, such as the site, is written up the same way in
that repository.

1. **Gather the facts before writing.** The workflow runs and their logs (`gh run list`, `gh run view --log`),
   the merged pull requests around the start, Sentry, Grafana and the alert emails. Every time is UTC and every
   claim links the run, pull request or log line that shows it. Never guess a cause; an unknown stays "not known
   yet".
2. **Write it as one issue**, titled "Postmortem: <what broke>, <date>, <start> to <end> UTC, <the cause in
   plain words>". In prose, no headings needed:
   - what was down, for whom, and for how long, then the fix's pull request;
   - the cause, traced to the change that introduced it and the moment it took effect;
   - why it lasted: what pointed away from the cause, what made it worse, what could not be seen;
   - the checks that would have caught it, earliest first, each filed as its own issue and linked;
   - what happens next and who does it.
3. **Blameless and plain.** Name changes and systems, not people. Short sentences, no em dashes. Say the
   uncomfortable part once.
4. **File the follow-ups** with the `write-issue` skill, each under its epic with the epic's Priority, and link them
   from the postmortem. Put the postmortem itself under the epic the incident belongs to.
5. **Update where things stand.** The page of where the work stands (platform's docs/now.md) gets one line linking
   the postmortem (`docs-upkeep`), and a runbook that was wrong or missing is fixed in the same session.

Show the person the title and first paragraph before filing; the write-up goes out under their name.
