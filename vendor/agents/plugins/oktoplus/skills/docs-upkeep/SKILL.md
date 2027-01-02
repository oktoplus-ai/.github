---
description: Keeps the OktoPlus docs true at the end of a piece of work, updating docs/now.md, docs/decisions.md, the ADRs, the glossary and any doc the change made wrong, in the same pull request. Use before opening a pull request that changes behaviour, a decision, a name, a system or what comes next, and when asked to update or fix the docs.
when_to_use: Finishing work that changes what is true, recording a decision, renaming a concept, or fixing a stale doc.
---

# Keep the docs current

`docs/README.md` is the map of the docs and its last section, Writing documentation, holds the rules. A doc
describes what is true now. One topic has one home; other docs link to it.

At the end of each piece of work, in the same pull request:

1. **`docs/now.md`.** If the work changes where things stand, what runs or what comes next, update the page. Keep
   it short and current; history never goes there.
2. **`docs/decisions.md`.** A decision made during the work gets one dated row. A question nobody has answered
   gets an open question with the next free number. Never decide a business rule in code.
3. **ADRs.** A structural choice gets an ADR (the `write-adr` skill). A decision the work shipped moves its ADR to
   Accepted; never leave a shipped decision Proposed.
4. **Every doc the change made wrong.** Search for the old name, behaviour or figure (`git grep -n "<old>"`) and
   fix each place, or link to the one home instead of repeating it. Names follow `docs/glossary.md`; a new concept
   gets its entry.
5. **Records stay as they were.** Dated records are history and are never updated; `docs/README.md`, Records, lists
   them, and `.github/scripts/check_doc_paths.py` skips them.

Writing: plain English, short sentences, no em dashes, no filler. Diagrams are Mermaid or D2, never ASCII art.
Paths in code spans must exist; CI checks them (`check_doc_paths.py`) and refuses ASCII diagrams
(`check_doc_diagrams.py`). Run both before you open the pull request.

In platform, if the change adds or alters a model, rerun `python3 backend/scripts/build_tables.py` so the table map
the `database` skill reads matches. Skills point to the docs instead of copying them, so a fact you changed in its
owner needs no skill edit; oktoplus-ai/agents' tests fail if a skill restates one its `rules/owned-facts.json` lists.
