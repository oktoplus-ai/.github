---
description: Keeps the OktoPlus docs true at the end of a piece of work, updating docs/now.md, docs/decisions.md, the ADRs, the glossary and any doc the change made wrong, in the same pull request. Use before opening a pull request that changes behaviour, a decision, a name, a system or what comes next, and when asked to update or fix the docs.
when_to_use: Finishing work that changes what is true, recording a decision, renaming a concept, or fixing a stale doc.
---

# Keep the docs current

A doc describes what is true now. One topic has one home; other docs link to it. The repository's `CLAUDE.md` says
which docs it keeps, where its map of them is with the writing rules, and which checks read them (in platform, the
map is docs/README.md and its last section, Writing documentation, holds the rules). Read that first.

At the end of each piece of work, in the same pull request:

1. **Where things stand.** If the repository keeps a page of where the work stands (platform's docs/now.md) and
   the work changes what runs or what comes next, update it. Keep it short and current; history never goes there.
2. **Decisions and open questions.** A decision made during the work is recorded where the repository's
   `CLAUDE.md` says (in platform, one dated row in docs/decisions.md). A question nobody has answered goes where it
   keeps open questions. Never decide a business rule in code.
3. **ADRs.** In platform, a structural choice gets an ADR (the `oktoplus-platform:write-adr` skill), and a decision
   the work shipped moves its ADR to Accepted; never leave a shipped decision Proposed.
4. **Every doc the change made wrong.** Search for the old name, behaviour or figure (`git grep -n "<old>"`) and
   fix each place, or link to the one home instead of repeating it. Names follow the repository's glossary when it
   has one (platform's docs/glossary.md); a new concept gets its entry.
5. **Records stay as they were.** Dated records are history and are never updated; the repository's docs map says
   which they are.

Writing: plain English, short sentences, no em dashes, no filler. Diagrams are Mermaid or D2, never ASCII art. Run
the doc checks the repository's `CLAUDE.md` names (in platform, the path and diagram checks under .github/scripts)
before you open the pull request.

In platform, if the change adds or alters a model, rerun `python3 backend/scripts/build_tables.py` so the table map
the `database` skill reads matches. Skills point to the docs instead of copying them, so a fact you changed in its
owner needs no skill edit; oktoplus-ai/agents' tests fail if a skill restates one its owned facts list.
